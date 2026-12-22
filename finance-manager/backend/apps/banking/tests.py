from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import BankAccount
from apps.transactions.models import BankTransaction

from .institutions import resolve_institution_name
from .models import BankingConnection
from .services import PluggyTemporaryError
from .tasks import delete_pluggy_transactions, sync_banking_connection, sync_pluggy_transaction_ids

User = get_user_model()


class PluggyIntegrationTests(APITestCase):
    def setUp(self):
        self.password = "SenhaSegura123!"
        self.user = User.objects.create_user(
            email="banco@example.com",
            username="banco",
            password=self.password,
        )
        login = self.client.post("/api/v1/auth/login/", {
            "email": self.user.email,
            "password": self.password,
        }, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    @patch("apps.banking.views.PluggyClient.create_connect_token", return_value="sandbox-token")
    def test_create_connect_token(self, create_connect_token):
        response = self.client.post("/api/v1/banking/connect-token/", {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["connect_token"], "sandbox-token")
        create_connect_token.assert_called_once_with(self.user.id)

    @patch("apps.banking.views.sync_banking_connection.delay")
    def test_complete_connection_is_isolated_by_user(self, sync_delay):
        response = self.client.post("/api/v1/banking/connections/complete/", {
            "item_id": "pluggy-item-123",
            "institution_name": "Instituição Sandbox",
        }, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        connection = BankingConnection.objects.get(item_id="pluggy-item-123")
        self.assertEqual(connection.user, self.user)
        sync_delay.assert_called_once_with(connection.id)

    def test_connection_list_does_not_expose_another_user(self):
        other = User.objects.create_user(email="outro@example.com", username="outro", password="SenhaSegura123!")
        BankingConnection.objects.create(user=other, item_id="outro-item")

        response = self.client.get("/api/v1/banking/connections/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    @patch("apps.banking.views.sync_banking_connection.delay")
    def test_sync_connection_requires_ownership(self, sync_delay):
        other = User.objects.create_user(email="outro2@example.com", username="outro2", password="SenhaSegura123!")
        connection = BankingConnection.objects.create(user=other, item_id="privado-item")

        response = self.client.post(f"/api/v1/banking/connections/{connection.id}/sync/", {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        sync_delay.assert_not_called()

    def test_disconnected_connection_accounts_and_transactions_are_hidden(self):
        active_connection = BankingConnection.objects.create(
            user=self.user,
            item_id="active-item",
            status=BankingConnection.Status.CONNECTED,
        )
        disconnected_connection = BankingConnection.objects.create(
            user=self.user,
            item_id="disconnected-item",
            status=BankingConnection.Status.DISCONNECTED,
        )
        active_account = BankAccount.objects.create(
            user=self.user,
            connection=active_connection,
            pluggy_id="active-account",
            type="BANK",
            name="Conta ativa",
            balance=100,
        )
        disconnected_account = BankAccount.objects.create(
            user=self.user,
            connection=disconnected_connection,
            pluggy_id="disconnected-account",
            type="BANK",
            name="Conta desconectada",
            balance=500,
        )
        BankTransaction.objects.create(
            user=self.user,
            account=active_account,
            pluggy_id="active-transaction",
            description="Ativa",
            amount=10,
            date="2026-12-17T12:00:00Z",
            type="CREDIT",
        )
        BankTransaction.objects.create(
            user=self.user,
            account=disconnected_account,
            pluggy_id="disconnected-transaction",
            description="Desconectada",
            amount=20,
            date="2026-12-17T12:00:00Z",
            type="DEBIT",
        )

        accounts_response = self.client.get("/api/v1/accounts/")
        transactions_response = self.client.get("/api/v1/transactions/")

        self.assertEqual(accounts_response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["pluggy_id"] for item in accounts_response.data], ["active-account"])
        self.assertEqual(transactions_response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["pluggy_id"] for item in transactions_response.data], ["active-transaction"])


class BankingDataImportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="dados@example.com", username="dados", password="SenhaSegura123!")
        self.connection = BankingConnection.objects.create(user=self.user, item_id="item-dados")

    @patch("apps.banking.tasks.PluggyClient")
    def test_sync_imports_and_updates_accounts_and_transactions(self, pluggy_client_class):
        client = pluggy_client_class.return_value
        client.get_item.return_value = {
            "status": "CONNECTED",
            "connector": {"name": "Banco Sandbox"},
        }
        client.get_accounts.return_value = [{
            "id": "account-1",
            "type": "BANK",
            "subtype": "CHECKING_ACCOUNT",
            "number": "1234",
            "name": "Conta Corrente",
            "balance": 100.50,
            "currencyCode": "BRL",
        }]
        client.list_transactions.return_value = {
            "results": [{
                "id": "transaction-1",
                "description": "PIX recebido",
                "descriptionRaw": "PIX recebido",
                "amount": 250.0,
                "currencyCode": "BRL",
                "date": "2026-12-17T12:00:00.000Z",
                "createdAt": "2026-12-17T12:01:00.000Z",
                "updatedAt": "2026-12-17T12:01:00.000Z",
                "category": "Transfer",
                "categoryId": "05000000",
                "status": "POSTED",
                "type": "CREDIT",
                "accountId": "account-1",
            }],
            "next": None,
        }

        sync_banking_connection.run(self.connection.id)

        self.connection.refresh_from_db()
        self.assertEqual(self.connection.institution_name, "Banco Sandbox")
        account = BankAccount.objects.get(pluggy_id="account-1")
        self.assertEqual(account.user, self.user)
        self.assertEqual(account.balance, 100.50)

        imported = BankTransaction.objects.get(pluggy_id="transaction-1")
        self.assertEqual(imported.account, account)
        self.assertEqual(imported.amount, 250)

        client.list_transactions.return_value["results"][0]["amount"] = 275.0
        sync_banking_connection.run(self.connection.id)

        imported.refresh_from_db()
        self.assertEqual(imported.amount, 275)
        self.assertEqual(BankTransaction.objects.filter(pluggy_id="transaction-1").count(), 1)

    @patch("apps.banking.tasks.PluggyClient")
    def test_sync_through_meupluggy_shows_the_real_bank(self, pluggy_client_class):
        client = pluggy_client_class.return_value
        client.get_item.return_value = {"status": "UPDATED", "connector": {"name": "MeuPluggy"}}
        client.get_accounts.return_value = [
            {"id": "a1", "type": "BANK", "name": "BANCO INTER", "bankData": {"transferNumber": "077/0001/123-4"}},
            {"id": "a2", "type": "CREDIT", "name": "GOLD", "bankData": None},
        ]
        client.list_transactions.return_value = {"results": [], "next": None}
        sync_banking_connection.run(self.connection.id)
        self.connection.refresh_from_db()
        self.assertEqual(self.connection.institution_name, "Banco Inter")

    def test_institution_name_rules(self):
        def account(name, number=None):
            return {"type": "BANK", "name": name, "bankData": {"transferNumber": number}}

        cases = [
            ("Itaú", [account("Conta", "077/1/1")], "", "Itaú"),  # conector direto já diz o banco
            ("MeuPluggy", [account("Conta Corrente", "260/1/1")], "", "Nubank"),
            ("MeuPluggy", [account("BANCO DO POVO")], "", "Banco do Povo"),
            ("MeuPluggy", [account("Conta Corrente")], "Banco Inter", "Banco Inter"),
            ("MeuPluggy", [], "", "MeuPluggy"),
            ("MeuPluggy", [account("x", "077/1/1"), account("y", "077/1/2")], "", "Banco Inter"),
        ]
        for connector, accounts, current, expected in cases:
            self.assertEqual(resolve_institution_name(connector, accounts, current), expected)

    def test_deleted_webhook_transaction_is_marked_once(self):
        account = BankAccount.objects.create(
            user=self.user,
            connection=self.connection,
            pluggy_id="account-delete",
            type="BANK",
            balance=0,
        )
        transaction = BankTransaction.objects.create(
            user=self.user,
            account=account,
            pluggy_id="transaction-delete",
            description="Lancamento",
            amount=10,
            date="2026-12-17T12:00:00Z",
            type="DEBIT",
        )

        delete_pluggy_transactions.run(["transaction-delete"])
        delete_pluggy_transactions.run(["transaction-delete"])

        transaction.refresh_from_db()
        self.assertIsNotNone(transaction.deleted_at)


class DisconnectAndRemoveTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="contas@example.com", username="contas", password="SenhaSegura123!",
        )
        self.client.force_authenticate(self.user)
        self.connection = BankingConnection.objects.create(user=self.user, item_id="item-contas", status="connected")
        self.account = BankAccount.objects.create(
            user=self.user, connection=self.connection, pluggy_id="conta-1", type="BANK", balance=10,
        )
        self.url = f"/api/v1/banking/connections/{self.connection.id}/"
        patcher = patch("apps.banking.views.PluggyClient")
        self.delete_item = patcher.start().return_value.delete_item
        self.addCleanup(patcher.stop)

    def listed(self):
        return [item["status"] for item in self.client.get("/api/v1/banking/connections/").data]

    def test_disconnect_keeps_the_account_listed_and_its_data(self):
        self.assertEqual(self.client.post(f"{self.url}disconnect/").data["status"], "disconnected")
        self.delete_item.assert_called_once_with("item-contas")
        self.assertEqual(self.listed(), ["disconnected"])
        self.assertTrue(BankAccount.objects.filter(id=self.account.id).exists())
        self.assertEqual(self.client.post(f"{self.url}sync/").status_code, 409)

    def test_remove_deletes_the_account_and_its_data(self):
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.delete_item.assert_called_once_with("item-contas")
        self.assertEqual(self.listed(), [])
        self.assertFalse(BankAccount.objects.exists())

    def test_disconnected_account_is_removed_without_calling_pluggy(self):
        BankingConnection.objects.update(status="disconnected")
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.delete_item.assert_not_called()

    def test_pluggy_failure_and_other_users_change_nothing(self):
        self.delete_item.side_effect = PluggyTemporaryError("falha")
        self.assertEqual(self.client.delete(self.url).status_code, 502)
        self.assertEqual(self.client.post(f"{self.url}disconnect/").status_code, 502)
        other = get_user_model().objects.create_user(email="x@example.com", username="x", password="SenhaSegura123!")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.delete(self.url).status_code, 404)
        self.assertEqual(self.client.post(f"{self.url}disconnect/").status_code, 404)
        self.connection.refresh_from_db()
        self.assertEqual(self.connection.status, "connected")

    def test_late_sync_does_not_reactivate_a_disconnected_account(self):
        BankingConnection.objects.update(status="disconnected")
        with patch("apps.banking.tasks.PluggyClient") as client:
            sync_banking_connection.run(self.connection.id)
        client.assert_not_called()
        self.assertEqual(self.listed(), ["disconnected"])
