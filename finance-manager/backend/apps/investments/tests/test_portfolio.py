from datetime import date, datetime, timedelta, timezone as tz
from decimal import Decimal as D
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.banking.models import BankingConnection
from apps.investments.models import (
    Investment, InvestmentSnapshot, InvestmentTransaction, PortfolioCashFlow, PortfolioSnapshot,
)
from apps.investments.services.cash_flows import rebuild_connection_cash_flows
from apps.investments.services.classification import classify_transaction
from apps.investments.services.portfolio import build_profitability, portfolio_today
from apps.investments.services.snapshots import capture_portfolio_snapshot
from apps.investments.tasks import capture_daily_snapshots

Type = InvestmentTransaction.Type
User = get_user_model()


class PortfolioMixin:
    def make_user(self, name="ana"):
        user = User.objects.create_user(email=f"{name}@example.com", username=name, password="SenhaSegura123!")
        connection = BankingConnection.objects.create(user=user, item_id=f"item-{name}", status="connected")
        return user, connection

    def make_investment(self, connection, external_id="inv-1", **values):
        defaults = {
            "user": connection.user, "name": external_id, "type": "EQUITY", "quantity": D("10"),
            "current_balance": D("1100"), "reference_date": portfolio_today(), "last_synced_at": timezone.now(),
            "transactions_synced_at": timezone.now(),
        }
        return Investment.objects.create(connection=connection, external_id=external_id, **{**defaults, **values})

    def move(self, investment, kind, days_ago, amount, quantity=None, direction=None, **values):
        default = "CREDIT" if kind == Type.BUY else "DEBIT"
        return InvestmentTransaction.objects.create(
            investment=investment, transaction_type=kind, direction=direction or default,
            external_id=f"tx-{InvestmentTransaction.objects.count()}", amount=amount, quantity=quantity,
            trade_date=portfolio_today() - timedelta(days=days_ago), **values,
        )

    def snapshot(self, days_ago, positions):
        day = portfolio_today() - timedelta(days=days_ago)
        result = PortfolioSnapshot.objects.create(
            user=positions[0][0].user, snapshot_date=day, total_balance=sum(value for _, value, _ in positions),
        )
        for investment, value, quantity in positions:
            InvestmentSnapshot.objects.create(
                portfolio_snapshot=result, investment=investment, balance=value, quantity=quantity, reference_date=day,
            )
        return result


class ClassificationTests(TestCase):
    def test_income_is_split_by_description(self):
        cases = {
            "Dividendos PETR4": Type.DIVIDEND, "Juros sobre capital próprio": Type.DIVIDEND, "JCP ITSA4": Type.DIVIDEND,
            "Pagamento de cupom semestral": Type.COUPON, "Juros CDB": Type.INTEREST,
            "Crédito": Type.OTHER_INCOME, None: Type.OTHER_INCOME,
        }
        for description, expected in cases.items():
            self.assertEqual(classify_transaction("INTEREST", description), expected, description)

    def test_other_types(self):
        for raw, expected in {
            "BUY": Type.BUY, "SELL": Type.SELL, "TAX": Type.TAX, "TRANSFER": Type.INTERNAL_TRANSFER,
            "AMORTIZATION": Type.AMORTIZATION, "NOVO": Type.OTHER, None: Type.OTHER,
        }.items():
            self.assertEqual(classify_transaction(raw), expected)

    def test_income_sent_as_sell_without_quantity(self):
        self.assertEqual(classify_transaction("SELL", "Rendimento"), Type.OTHER_INCOME)
        self.assertEqual(classify_transaction("SELL", "Dividendos", D("0")), Type.DIVIDEND)
        self.assertEqual(classify_transaction("SELL", "Rendimento", D("5")), Type.SELL)
        self.assertEqual(classify_transaction("SELL", "Resgate com rendimentos"), Type.SELL)


class ReclassifyCommandTests(PortfolioMixin, TestCase):
    def test_stored_income_stops_hiding_the_invested_amount(self):
        user, connection = self.make_user()
        investment = self.make_investment(connection)
        self.move(investment, Type.BUY, 60, D("1000"), D("10"), raw_data={"type": "BUY"})
        income = self.move(
            investment, Type.SELL, 30, D("8"), description="Rendimento", raw_data={"type": "SELL"},
        )
        rebuild_connection_cash_flows(connection)
        self.assertIsNone(build_profitability(user)["net_invested"])

        call_command("reclassify_transactions", "--dry-run", stdout=StringIO())
        income.refresh_from_db()
        self.assertEqual(income.transaction_type, Type.SELL)

        for _ in range(2):  # idempotente
            call_command("reclassify_transactions", stdout=StringIO())
            income.refresh_from_db()
            self.assertEqual(income.transaction_type, Type.OTHER_INCOME)
            self.assertEqual(PortfolioCashFlow.objects.count(), 1)
            data = build_profitability(user)
            self.assertEqual((data["net_invested"], data["income"]["received_in_cash"]), (D("1000"), D("8")))


class CashFlowTests(PortfolioMixin, TestCase):
    def setUp(self):
        self.user, self.connection = self.make_user()
        self.first = self.make_investment(self.connection)
        self.second = self.make_investment(self.connection, "inv-2")

    def flows(self):
        return list(PortfolioCashFlow.objects.values_list("flow_type", "amount"))

    def test_same_day_swap_is_internal(self):
        self.move(self.first, Type.SELL, 5, D("1000"), D("10"))
        self.move(self.second, Type.BUY, 5, D("1000"), D("10"))
        rebuild_connection_cash_flows(self.connection)
        self.assertEqual(self.flows(), [])

    def test_only_the_excess_is_external(self):
        self.move(self.first, Type.SELL, 5, D("1000"), D("10"))
        self.move(self.second, Type.BUY, 5, D("900"), D("9"))
        self.move(self.second, Type.BUY, 5, D("600"), D("6"))
        rebuild_connection_cash_flows(self.connection)
        self.assertEqual(sum(amount for _, amount in self.flows()), D("500"))
        self.assertEqual({kind for kind, _ in self.flows()}, {"contribution"})

    def test_income_is_not_a_capital_flow_but_paid_amortization_is(self):
        self.move(self.first, Type.DIVIDEND, 5, D("50"))
        self.move(self.first, Type.AMORTIZATION, 4, D("80"))
        rebuild_connection_cash_flows(self.connection)
        self.assertEqual(self.flows(), [("withdrawal", D("80"))])

    def test_rebuild_is_idempotent_and_reconciles_late_transactions(self):
        self.move(self.second, Type.BUY, 5, D("1000"), D("10"))
        rebuild_connection_cash_flows(self.connection)
        original = PortfolioCashFlow.objects.get()
        rebuild_connection_cash_flows(self.connection)
        self.assertEqual(PortfolioCashFlow.objects.get(), original)
        self.move(self.first, Type.SELL, 5, D("400"), D("4"))
        rebuild_connection_cash_flows(self.connection)
        original.refresh_from_db()
        self.assertEqual(original.amount, D("600"))


class ProfitabilityTests(PortfolioMixin, TestCase):
    def setUp(self):
        self.user, self.connection = self.make_user()

    def build(self, *args, **kwargs):
        rebuild_connection_cash_flows(self.connection)
        return build_profitability(self.user, *args, **kwargs)

    def test_income_is_separate_and_never_counted_twice(self):
        # Comprou 10 por 1000; hoje valem 1100, já com 30 de juros reinvestidos. Recebeu 50 em dinheiro.
        item = self.make_investment(self.connection)
        self.move(item, Type.BUY, 365, D("1000"), D("10"))
        self.move(item, Type.DIVIDEND, 100, D("50"))
        self.move(item, Type.INTEREST, 90, D("30"), direction="CREDIT")
        data = self.build()
        income = data["income"]
        self.assertEqual((income["dividends"], income["interest"]), (D("50"), D("30")))
        self.assertEqual((income["received_in_cash"], income["reinvested"]), (D("50"), D("30")))
        self.assertEqual(data["total_profit"], D("150"))
        self.assertEqual(data["valuation_gain"], D("70"))
        self.assertEqual(data["valuation_gain"] + income["total"], data["total_profit"])
        self.assertEqual(data["methods"]["simple"]["value"], D("10"))
        self.assertEqual(data["methods"]["simple"]["value_with_income"], D("15"))
        self.assertGreater(data["methods"]["xirr"]["value"], D("15"))

    def test_realized_unrealized_and_income_add_up_to_total(self):
        item = self.make_investment(self.connection, quantity=D("6"), current_balance=D("780"))
        self.move(item, Type.BUY, 300, D("1000"), D("10"))
        self.move(item, Type.SELL, 200, D("480"), D("4"))
        self.move(item, Type.COUPON, 100, D("25"))
        data = self.build()
        self.assertEqual(data["net_invested"], D("520"))
        self.assertEqual(data["realized_profit"], D("80"))
        self.assertEqual(data["unrealized_profit"], D("180"))
        self.assertEqual(data["total_profit"], D("285"))

    def test_amortization_returns_principal_without_profit(self):
        item = self.make_investment(self.connection, current_balance=D("800"))
        self.move(item, Type.BUY, 300, D("1000"), D("10"))
        self.move(item, Type.AMORTIZATION, 100, D("200"), D("10"))
        data = self.build()
        self.assertEqual((data["net_invested"], data["total_profit"]), (D("800"), D("0")))
        self.assertEqual((data["income"]["amortizations"], data["income"]["total"]), (D("200"), D("0")))

    def test_incomplete_history_uses_labeled_provider_capital_and_hides_the_rest(self):
        item = self.make_investment(self.connection, invested_amount=D("1000"))
        self.move(item, Type.BUY, 30, D("300"), D("3"))
        data = self.build()
        self.assertEqual(data["net_invested_source"], "provider")
        self.assertEqual(data["methods"]["simple"]["value"], D("10"))
        self.assertIsNone(data["total_profit"])
        self.assertIsNone(data["realized_profit"])
        self.assertEqual(data["methods"]["xirr"]["reason"], "incomplete_history")

    def test_no_investments_and_missing_balance(self):
        data = self.build()
        self.assertIsNone(data["current_balance"])
        self.assertEqual(data["data_quality"]["reason"], "no_investments")
        self.make_investment(self.connection, current_balance=None)
        self.assertEqual(self.build()["data_quality"]["reason"], "missing_balance")

    def test_zero_values(self):
        self.make_investment(self.connection, current_balance=D("0"), quantity=D("0"))
        data = self.build()
        self.assertEqual(data["current_balance"], D("0"))
        self.assertEqual(data["methods"]["simple"]["reason"], "non_positive_capital")

    def test_unmatched_transfer_makes_portfolio_unavailable(self):
        item = self.make_investment(self.connection)
        self.move(item, Type.INTERNAL_TRANSFER, 30, D("1000"), D("10"), direction="CREDIT")
        self.assertEqual(self.build()["methods"]["xirr"]["reason"], "unresolved_transfer")

    def test_foreign_currency_is_not_summed(self):
        self.make_investment(self.connection)
        self.make_investment(self.connection, "usd", currency_code="USD", current_balance=D("9999"))
        data = self.build()
        self.assertEqual(data["current_balance"], D("1100"))
        self.assertIn("unsupported_currency", [item["code"] for item in data["data_quality"]["warnings"]])

    def test_stale_balance_is_flagged(self):
        self.make_investment(self.connection, reference_date=portfolio_today() - timedelta(days=30))
        data = self.build()
        self.assertEqual(data["data_quality"]["status"], "stale")
        self.assertEqual(data["reference_date"], portfolio_today() - timedelta(days=30))

    def test_period_starts_from_previous_close(self):
        today = date(2026, 6, 10)
        with patch("apps.investments.services.portfolio.portfolio_today", return_value=today):
            item = self.make_investment(self.connection, reference_date=today, current_balance=D("1650"), quantity=D("15"))
            for day, value, quantity in (
                (date(2026, 5, 31), D("1000"), D("10")), (date(2026, 6, 5), D("1600"), D("15")), (today, D("1650"), D("15")),
            ):
                snap = PortfolioSnapshot.objects.create(user=self.user, snapshot_date=day, total_balance=value)
                InvestmentSnapshot.objects.create(
                    portfolio_snapshot=snap, investment=item, balance=value, quantity=quantity, reference_date=day)
            InvestmentTransaction.objects.create(
                investment=item, external_id="b", transaction_type=Type.BUY, direction="CREDIT",
                trade_date=date(2026, 6, 5), amount=D("500"), quantity=D("5"))
            data = self.build("month")
            self.assertEqual(data["opening_balance"], D("1000"))
            self.assertEqual(data["methods"]["simple"]["value"], D("10"))
            self.assertEqual(data["methods"]["twr"]["value"], D("13.4375"))  # 1,10 x 1,03125
            self.assertEqual(self.build("year")["methods"]["twr"]["reason"], "no_baseline_snapshot")

    def test_twr_of_swap_inside_portfolio(self):
        sold = self.make_investment(self.connection, "sold", current_balance=D("0"), quantity=D("0"))
        bought = self.make_investment(self.connection, "bought", current_balance=D("1100"), quantity=D("5"))
        self.move(sold, Type.BUY, 3, D("900"), D("10"))
        self.move(sold, Type.SELL, 1, D("1000"), D("10"))
        self.move(bought, Type.BUY, 1, D("1000"), D("5"))
        self.snapshot(2, [(sold, D("1000"), D("10"))])
        self.snapshot(1, [(sold, D("0"), D("0")), (bought, D("1000"), D("5"))])
        self.snapshot(0, [(sold, D("0"), D("0")), (bought, D("1100"), D("5"))])
        data = self.build()
        self.assertEqual(data["methods"]["twr"]["value"], D("10"))
        self.assertEqual(data["external_contributions"], D("900"))
        self.assertEqual(data["external_withdrawals"], D("0"))
        self.assertEqual(data["total_profit"], D("200"))


class AssetClassTests(PortfolioMixin, APITestCase):
    """CDB vendido para comprar ações no mesmo dia; um ETF completa a renda variável."""

    base = "/api/v1/investments/"

    def setUp(self):
        self.user, self.connection = self.make_user()
        self.bond = self.make_investment(
            self.connection, "cdb", type="FIXED_INCOME", quantity=D("5"), current_balance=D("600"))
        self.stock = self.make_investment(self.connection, "stock", quantity=D("10"), current_balance=D("1100"))
        self.etf = self.make_investment(self.connection, "etf", type="ETF", quantity=D("1"), current_balance=D("550"))
        self.move(self.bond, Type.BUY, 30, D("1500"), D("15"))
        self.move(self.bond, Type.SELL, 2, D("1000"), D("10"))
        self.move(self.stock, Type.BUY, 2, D("1000"), D("10"))
        self.move(self.etf, Type.BUY, 2, D("500"), D("1"))
        self.move(self.stock, Type.DIVIDEND, 1, D("15"))
        self.move(self.bond, Type.INTEREST, 1, D("7"))
        rebuild_connection_cash_flows(self.connection)
        self.snapshot(1, [(self.bond, D("550"), D("5")), (self.stock, D("1000"), D("10")), (self.etf, D("500"), D("1"))])
        capture_portfolio_snapshot(self.user)
        self.client.force_authenticate(self.user)

    def test_variable_income_has_its_own_perimeter(self):
        data = build_profitability(self.user, asset_class="variable_income")
        self.assertEqual((data["current_balance"], data["net_invested"]), (D("1650"), D("1500")))
        self.assertEqual((data["external_contributions"], data["external_withdrawals"]), (D("1500"), D("0")))
        self.assertEqual(data["methods"]["simple"]["value"], D("10"))
        self.assertEqual(data["methods"]["twr"]["value"], D("10"))
        self.assertEqual((data["income"]["dividends"], data["income"]["interest"]), (D("15"), D("0")))
        self.assertEqual(data["total_profit"], D("165"))

    def test_classes_add_up_to_the_portfolio(self):
        whole = build_profitability(self.user)
        parts = [build_profitability(self.user, asset_class=name) for name in ("variable_income", "fixed_income")]
        for key in ("current_balance", "net_invested", "total_profit", "realized_profit"):
            self.assertEqual(sum(part[key] for part in parts), whole[key], key)
        self.assertEqual(whole["external_contributions"], D("2000"))

    def test_api_filters_by_class(self):
        query = {"asset_class": "variable_income"}
        self.assertEqual({item["name"] for item in self.client.get(self.base, query).data}, {"stock", "etf"})
        snapshots = self.client.get(f"{self.base}snapshots/", query).data
        self.assertEqual([item["total_balance"] for item in snapshots], ["1500.00", "1650.00"])
        self.assertEqual(snapshots[-1]["simple_return"], "10.0000")
        response = self.client.get(f"{self.base}profitability/", query)
        self.assertEqual((response.data["asset_class"], response.data["current_balance"]), ("variable_income", "1650.00"))
        empty = self.client.get(f"{self.base}profitability/", {"asset_class": "coe"}).data
        self.assertEqual(empty["data_quality"]["reason"], "no_investments")
        for path in ("", "snapshots/", "profitability/"):
            self.assertEqual(self.client.get(self.base + path, {"asset_class": "x"}).status_code, 400)


class SnapshotTests(PortfolioMixin, TestCase):
    def setUp(self):
        self.user, self.connection = self.make_user()
        self.item = self.make_investment(self.connection, invested_amount=D("1000"))

    def test_daily_snapshot_is_idempotent_and_preserves_past(self):
        old = self.snapshot(1, [(self.item, D("500"), D("10"))])
        self.assertEqual(capture_daily_snapshots(), 1)
        call_command("capture_snapshots", user_id=self.user.id, verbosity=0, stdout=open("/dev/null", "w"))
        self.assertEqual(PortfolioSnapshot.objects.count(), 2)
        self.assertEqual(InvestmentSnapshot.objects.count(), 2)
        old.refresh_from_db()
        self.assertEqual(old.total_balance, D("500"))
        today = PortfolioSnapshot.objects.latest("snapshot_date")
        self.assertEqual((today.total_balance, today.invested_amount), (D("1100"), D("1000")))

    def test_real_reference_date_is_stored(self):
        reference = portfolio_today() - timedelta(days=20)
        Investment.objects.update(reference_date=reference)
        snapshot = capture_portfolio_snapshot(self.user)
        self.assertTrue(snapshot.is_stale)
        self.assertEqual(snapshot.reference_date, reference)

    def test_no_snapshot_without_balance_or_connection(self):
        Investment.objects.update(current_balance=None)
        self.assertEqual(capture_daily_snapshots(), 0)
        BankingConnection.objects.update(status="disconnected")
        self.assertEqual(capture_daily_snapshots(), 0)

    def test_day_follows_manaus(self):
        # 03:30 UTC ainda é o dia anterior em Manaus (UTC-4), mas já é o seguinte em São Paulo.
        with patch("django.utils.timezone.now", return_value=datetime(2026, 7, 2, 3, 30, tzinfo=tz.utc)):
            self.assertEqual(portfolio_today(), date(2026, 7, 1))


class InvestmentApiTests(PortfolioMixin, APITestCase):
    base = "/api/v1/investments/"

    def setUp(self):
        self.user, self.connection = self.make_user()
        self.other, other_connection = self.make_user("bia")
        self.mine = self.make_investment(self.connection, invested_amount=D("1000"), raw_data={"owner": "Ana"})
        self.theirs = self.make_investment(other_connection, "privado", current_balance=D("777"))
        capture_daily_snapshots()
        self.client.force_authenticate(self.user)

    def test_requires_authentication(self):
        self.client.force_authenticate(None)
        for path in ("", "summary/", "profitability/", "snapshots/", f"{self.mine.id}/"):
            self.assertEqual(self.client.get(self.base + path).status_code, 401, path)

    def test_user_isolation(self):
        listed = self.client.get(self.base).data
        self.assertEqual([item["id"] for item in listed], [self.mine.id])
        self.assertNotIn("raw_data", listed[0])
        self.assertEqual(self.client.get(f"{self.base}summary/").data["current_balance"], "1100.00")
        self.assertEqual([item["total_balance"] for item in self.client.get(f"{self.base}snapshots/").data], ["1100.00"])
        for path in (
            f"{self.theirs.id}/", f"{self.theirs.id}/transactions/", f"profitability/?investment_id={self.theirs.id}",
            f"snapshots/?investment_id={self.theirs.id}",
        ):
            self.assertEqual(self.client.get(self.base + path).status_code, 404, path)

    def test_profitability_filters(self):
        response = self.client.get(f"{self.base}profitability/", {"method": "simple", "investment_id": self.mine.id})
        self.assertEqual(list(response.data["methods"]), ["simple"])
        self.assertEqual(response.data["methods"]["simple"]["value"], "10.0000")
        for query in ({"method": "magic"}, {"period": "week"}, {"investment_id": "x"}):
            self.assertEqual(self.client.get(f"{self.base}profitability/", query).status_code, 400, query)
        for period in ("month", "year", "12m", "total"):
            self.assertEqual(self.client.get(f"{self.base}profitability/", {"period": period}).status_code, 200)

    @patch("apps.investments.views.sync_connection_investments.delay")
    def test_sync_only_queues_own_active_connections(self, delay):
        self.assertEqual(self.client.post(f"{self.base}sync/", {}, format="json").status_code, 202)
        delay.assert_called_once_with(self.connection.id, full=False)
        BankingConnection.objects.filter(user=self.user).update(status="disconnected")
        self.assertEqual(self.client.post(f"{self.base}sync/", {}, format="json").status_code, 404)
        self.assertEqual(self.client.get(self.base).data, [])
