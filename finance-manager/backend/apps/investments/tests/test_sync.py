from datetime import date
from decimal import Decimal as D
from unittest.mock import patch

from celery.exceptions import Retry
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase

from apps.banking.models import BankingConnection
from apps.banking.services import PluggyClient, PluggyPermanentError, PluggyTemporaryError
from apps.investments.models import (
    Investment, InvestmentSyncState, InvestmentTransaction, PortfolioCashFlow, PortfolioSnapshot,
)
from apps.investments.services.sync import market_date
from apps.investments.tasks import sync_connection_investments


def investment_payload(**values):
    return {
        "id": "inv-1", "itemId": "item", "type": "EQUITY", "subtype": "STOCK", "name": "Ação", "code": "ABCD3",
        "currencyCode": "BRL", "balance": 1100.0, "quantity": 10, "value": 110.0, "amountOriginal": 1000.0,
        "date": "2026-12-17T00:00:00.000Z", "status": "ACTIVE", "owner": "Titular", **values,
    }


def transaction_payload(**values):
    return {
        "id": "tx-1", "type": "BUY", "movementType": "CREDIT", "amount": 1000.0, "quantity": 10, "value": 100.0,
        "date": "2025-12-17T00:00:00.000Z", "tradeDate": None, "netAmount": None, "description": None, **values,
    }


class SyncTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(email="s@example.com", username="s", password="SenhaSegura123!")
        self.connection = BankingConnection.objects.create(user=user, item_id="item", status="connected")
        patcher = patch("apps.investments.services.sync.PluggyClient")
        self.client_mock = patcher.start().return_value
        self.addCleanup(patcher.stop)
        self.client_mock.get_item.return_value = {"statusDetail": {"investments": {"isUpdated": True}}}
        self.positions([investment_payload()])
        self.movements([transaction_payload()])

    def positions(self, results):
        self.client_mock.list_investments.return_value = {"results": results, "next": None}

    def movements(self, results):
        self.client_mock.list_investment_transactions.side_effect = None
        self.client_mock.list_investment_transactions.return_value = {"results": results, "next": None}

    def run_sync(self, **kwargs):
        sync_connection_investments.run(self.connection.id, **kwargs)
        return InvestmentSyncState.objects.get(connection=self.connection)

    def test_import_is_idempotent_and_updates_positions(self):
        self.assertEqual(self.run_sync().status, "success")
        self.positions([investment_payload(balance=1200.0)])
        self.run_sync()
        investment = Investment.objects.get()
        self.assertEqual(investment.current_balance, D("1200"))
        self.assertEqual(investment.reference_date, date(2026, 12, 17))
        self.assertEqual(investment.raw_data["owner"], "Titular")
        for model in (InvestmentTransaction, PortfolioCashFlow, PortfolioSnapshot):
            self.assertEqual(model.objects.count(), 1, model)

    def test_second_sync_is_incremental_unless_full(self):
        self.run_sync()
        self.assertIsNone(self.client_mock.list_investment_transactions.call_args.kwargs["created_at_from"])
        self.run_sync()
        self.assertIsNotNone(self.client_mock.list_investment_transactions.call_args.kwargs["created_at_from"])
        self.run_sync(full=True)
        self.assertIsNone(self.client_mock.list_investment_transactions.call_args.kwargs["created_at_from"])

    def test_cursor_pagination(self):
        self.client_mock.list_investment_transactions.side_effect = [
            {"results": [transaction_payload()], "next": "?after=abc"},
            {"results": [transaction_payload(id="tx-2")], "next": None},
        ]
        self.run_sync()
        self.assertEqual(InvestmentTransaction.objects.count(), 2)
        self.assertEqual(self.client_mock.list_investment_transactions.call_args.kwargs["next_query"], "?after=abc")

    def test_missing_fields_stay_null_and_invalid_rows_are_reported(self):
        self.positions([{"id": "inv-1", "balance": 0, "quantity": "abc"}])
        self.movements([{"id": "tx-1", "type": "TRANSFER", "date": "2026-01-02"}, {"id": "sem-data", "type": "BUY"}])
        self.assertEqual(self.run_sync().status, "partial")
        investment = Investment.objects.get()
        self.assertEqual(investment.current_balance, D("0"))
        self.assertIsNone(investment.quantity)
        self.assertIsNone(investment.invested_amount)
        self.assertIsNone(InvestmentTransaction.objects.get().amount)

    def test_temporary_failure_retries_without_partial_data(self):
        self.client_mock.list_investment_transactions.side_effect = PluggyTemporaryError("x", status_code=429)
        with patch.object(sync_connection_investments, "retry", side_effect=Retry()) as retry:
            with self.assertRaises(Retry):
                self.run_sync()
        self.assertEqual(retry.call_args.kwargs["countdown"], 120)
        self.assertFalse(Investment.objects.exists())
        self.assertEqual(InvestmentSyncState.objects.get().status, "error")
        self.movements([transaction_payload()])
        self.assertEqual(self.run_sync().status, "success")

    def test_permanent_failure_keeps_data_and_banking_status(self):
        self.run_sync()
        self.client_mock.list_investments.side_effect = PluggyPermanentError("x", status_code=403)
        self.assertEqual(self.run_sync().status, "error")
        self.assertTrue(Investment.objects.get().is_reported)
        self.connection.refresh_from_db()
        self.assertEqual(self.connection.status, "connected")

    def test_position_no_longer_listed_is_kept(self):
        self.run_sync()
        self.positions([])
        self.client_mock.get_item.return_value = {"statusDetail": {"investments": {"isUpdated": False}}}
        self.run_sync()
        self.assertTrue(Investment.objects.get().is_reported)
        self.client_mock.get_item.return_value = {}
        self.run_sync()
        self.assertFalse(Investment.objects.get().is_reported)
        self.assertEqual(InvestmentTransaction.objects.count(), 1)


class ClientAndDateTests(SimpleTestCase):
    def test_market_dates(self):
        self.assertEqual(market_date("2026-01-10T00:00:00.000Z"), date(2026, 1, 10))
        self.assertEqual(market_date("2026-01-10T03:00:00.000Z"), date(2026, 1, 10))
        self.assertEqual(market_date("2026-01-11T01:30:00.000Z"), date(2026, 1, 10))
        self.assertEqual(market_date("2026-01-10"), date(2026, 1, 10))
        self.assertIsNone(market_date("inválida"))
        self.assertIsNone(market_date(None))

    def test_endpoints_and_cursor(self):
        with patch.object(PluggyClient, "_request", return_value={}) as request:
            client = PluggyClient()
            client.list_investments("item", next_query="?itemId=item&after=c1")
            request.assert_called_with("GET", "/v2/investments", params={"itemId": "item", "after": "c1"})
            client.list_investment_transactions("inv", created_at_from="2026-01-01T00:00:00.000Z")
            request.assert_called_with(
                "GET", "/v2/investments/inv/transactions", params={"createdAtFrom": "2026-01-01T00:00:00.000Z"})
