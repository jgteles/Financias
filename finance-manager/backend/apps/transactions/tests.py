from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import BankAccount
from apps.banking.models import BankingConnection
from apps.banking.tasks import upsert_pluggy_transaction

from .models import BankTransaction


class TransactionTestCase(APITestCase):
    def setUp(self):
        self.user = self.create_user("dona")
        self.account = self.create_account(self.user, "dona")
        self.transaction = self.create_transaction("tx-1", days_ago=1)
        self.url = f"/api/v1/transactions/{self.transaction.id}/"
        self.client.force_authenticate(self.user)

    def create_user(self, name):
        return get_user_model().objects.create_user(username=name, email=f"{name}@example.com", password="Senha-de-teste-1")

    def create_account(self, user, key):
        connection = BankingConnection.objects.create(user=user, item_id=f"item-{key}", status="connected")
        return BankAccount.objects.create(user=user, connection=connection, pluggy_id=f"acc-{key}", type="BANK", name="Conta")

    def create_transaction(self, pluggy_id, days_ago):
        return BankTransaction.objects.create(
            user=self.user, account=self.account, pluggy_id=pluggy_id, description="Pix", amount="-10",
            date=timezone.now() - timedelta(days=days_ago), category="Transfers", type="DEBIT",
        )


class TransactionApiTests(TransactionTestCase):
    def test_user_can_classify_and_restore_the_bank_category(self):
        response = self.client.patch(self.url, {"custom_category": "  Aluguel "}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.data["custom_category"], response.data["category"]), ("Aluguel", "Transfers"))
        self.client.patch(self.url, {"custom_category": ""}, format="json")
        self.transaction.refresh_from_db()
        self.assertEqual(self.transaction.custom_category, "")

    def test_only_the_category_can_be_changed(self):
        self.client.patch(self.url, {"custom_category": "Lazer", "amount": "999", "category": "X"}, format="json")
        self.transaction.refresh_from_db()
        self.assertEqual((str(self.transaction.amount), self.transaction.category), ("-10.00", "Transfers"))
        self.assertEqual(self.client.patch(self.url, {}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(self.url, {"custom_category": "x" * 61}, format="json").status_code, 400)

    def test_other_users_cannot_classify(self):
        self.client.force_authenticate(self.create_user("outra"))
        self.assertEqual(self.client.patch(self.url, {"custom_category": "Lazer"}, format="json").status_code, 404)

    def test_sync_keeps_the_chosen_category(self):
        self.client.patch(self.url, {"custom_category": "Aluguel"}, format="json")
        upsert_pluggy_transaction(self.account, {"id": "tx-1", "description": "Pix", "amount": -10, "category": "Services", "type": "DEBIT"})
        self.transaction.refresh_from_db()
        self.assertEqual((self.transaction.category, self.transaction.custom_category), ("Services", "Aluguel"))

    def test_period_returns_everything_and_default_is_limited(self):
        now = timezone.now()
        BankTransaction.objects.bulk_create([
            BankTransaction(user=self.user, account=self.account, pluggy_id=f"b-{i}", description="Pix", amount="-1", date=now - timedelta(days=5), type="DEBIT")
            for i in range(505)
        ])
        old = self.create_transaction("antiga", days_ago=60)
        self.assertEqual(len(self.client.get("/api/v1/transactions/").data), 500)
        period = {"start": (now - timedelta(days=30)).isoformat(), "end": now.isoformat()}
        data = self.client.get("/api/v1/transactions/", period).data
        self.assertEqual(len(data), 506)
        self.assertNotIn(old.id, [item["id"] for item in data])
        self.assertEqual(self.client.get("/api/v1/transactions/", {"start": "ontem"}).status_code, 400)


class InternalTransferTests(TransactionTestCase):
    def setUp(self):
        super().setUp()
        self.now = timezone.now()
        self.inter = self.create_account(self.user, "inter")
        self.mercado = self.create_account(self.user, "mercado")
        for account, code in ((self.inter, "077"), (self.mercado, "323")):
            account.bank_data = {"transferNumber": f"{code}/0001/123-4"}
            account.save()

    def transfer(self, key, account, amount, minutes=0, bank=None, **extra):
        kind = "CREDIT" if amount > 0 else "DEBIT"
        side = "payer" if kind == "CREDIT" else "receiver"
        return BankTransaction.objects.create(**{
            "user": self.user, "account": account, "pluggy_id": key, "description": "Pix", "amount": amount,
            "date": self.now - timedelta(minutes=minutes), "category": "Same person transfer", "type": kind,
            "operation_type": "PIX", "payment_data": {side: {"routingNumber": bank}}, **extra,
        })

    def internal(self):
        return {item["pluggy_id"] for item in self.client.get("/api/v1/transactions/").data if item["is_internal_transfer"]}

    def test_both_sides_registered_do_not_count(self):
        self.transfer("saida", self.inter, -100)
        self.transfer("entrada", self.mercado, 100, minutes=60)
        self.assertEqual(self.internal(), {"saida", "entrada"})

    def test_transfer_with_an_outside_account_counts(self):
        self.transfer("salario", self.inter, 3000, bank="237")
        self.transfer("para-fora", self.inter, -50)
        self.assertEqual(self.internal(), set())

    def test_outside_bank_is_never_paired_by_coincidence(self):
        self.transfer("salario", self.inter, 100, bank="237")
        self.transfer("saida", self.mercado, -100, bank="237")
        self.assertEqual(self.internal(), set())

    def test_receiving_fee_is_accepted_only_at_the_same_moment(self):
        self.transfer("saida", self.inter, -100)
        self.transfer("com-tarifa", self.mercado, 99, minutes=1)
        self.transfer("saida-2", self.inter, -200)
        self.transfer("horas-depois", self.mercado, 198, minutes=300)
        self.assertEqual(self.internal(), {"saida", "com-tarifa"})

    def test_each_transfer_is_paired_once(self):
        self.transfer("saida", self.inter, -100)
        self.transfer("perto", self.mercado, 100, minutes=1)
        self.transfer("longe", self.mercado, 100, minutes=90)
        self.assertEqual(self.internal(), {"saida", "perto"})

    def test_reserves_inside_the_account_do_not_count(self):
        self.transfer("reserva", self.mercado, -30, operation_type="TRANSFERENCIA_SALDO_RESERVADO")
        self.assertEqual(self.internal(), {"reserva"})

    def test_disconnected_account_becomes_an_outside_account(self):
        self.transfer("saida", self.inter, -100)
        self.transfer("entrada", self.mercado, 100)
        self.mercado.connection.status = "disconnected"
        self.mercado.connection.save()
        self.assertEqual(self.internal(), set())

    def test_user_category_decides_what_is_a_transfer(self):
        out = self.transfer("saida", self.inter, -100, category="Transfers", custom_category="Transferência entre suas contas")
        self.transfer("entrada", self.mercado, 100)
        self.assertEqual(self.internal(), {"saida", "entrada"})
        response = self.client.patch(f"/api/v1/transactions/{out.id}/", {"custom_category": "Lazer"}, format="json")
        self.assertFalse(response.data["is_internal_transfer"])
        self.assertEqual(self.internal(), set())
