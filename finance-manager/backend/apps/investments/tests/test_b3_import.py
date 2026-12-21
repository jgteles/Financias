from datetime import date, datetime
from decimal import Decimal as D
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from openpyxl import Workbook
from rest_framework.test import APITestCase

from apps.investments.models import InvestmentTransaction, PortfolioCashFlow
from apps.investments.services.b3_import import drop_superseded
from apps.investments.services.b3_statement import StatementError, parse_code, parse_number, read_statement
from apps.investments.services.portfolio import build_profitability

from .test_portfolio import PortfolioMixin

Type = InvestmentTransaction.Type
TRADE_HEADER = [
    "Data do Negócio", "Tipo de Movimentação", "Mercado", "Prazo/Vencimento", "Instituição",
    "Código de Negociação", "Quantidade", "Preço", "Valor",
]
MOVEMENT_HEADER = [
    "Entrada/Saída", "Data", "Movimentação", "Produto", "Instituição", "Quantidade", "Preço unitário", "Valor da Operação",
]


def workbook(header, rows):
    book, output = Workbook(), BytesIO()
    for line in (header, *rows):
        book.active.append(line)
    book.save(output)
    output.seek(0)
    return output


def trade(day, side, code, quantity, price, broker="CORRETORA A"):
    return [day, side, "Mercado à Vista", "-", broker, code, quantity, price, quantity * price]


def movement(day, label, code, quantity, amount="-", side="Credito", price="-"):
    return [side, day, label, f"{code} - EMPRESA SA", "CORRETORA A", quantity, price, amount]


class StatementTests(SimpleTestCase):
    def test_numbers_and_codes(self):
        self.assertEqual(parse_number(" R$ 1.234,56 ", 2), D("1234.56"))
        self.assertEqual(parse_number(10.5, 2), D("10.50"))
        self.assertIsNone(parse_number("-", 2))
        self.assertEqual(parse_code("CMIG4F"), "CMIG4")
        self.assertEqual(parse_code("GARE11 - FII GUARDIAN"), "GARE11")
        self.assertEqual(parse_code("Tesouro Selic 2029"), "Tesouro Selic 2029")

    def test_header_can_be_below_a_title_and_dates_can_be_text_or_date(self):
        file = workbook(["Extrato"], [TRADE_HEADER, trade("05/01/2024", "Compra", "ABCD3", 1, 10.0),
                                      trade(datetime(2024, 1, 8), "Venda", "ABCD3F", 1, 12.0)])
        rows = read_statement(file).rows
        self.assertEqual([row.trade_date for row in rows], [date(2024, 1, 5), date(2024, 1, 8)])
        self.assertEqual([row.transaction_type for row in rows], [Type.BUY, Type.SELL])

    def test_identical_rows_are_distinct_and_stable(self):
        lines = [trade("05/01/2024", "Compra", "ABCD3", 1, 10.0)] * 2
        first, second = (read_statement(workbook(TRADE_HEADER, lines)).rows for _ in range(2))
        self.assertEqual(len({row.external_id for row in first}), 2)
        self.assertEqual(first, second)

    def test_unknown_movements_are_reported_not_guessed(self):
        statement = read_statement(workbook(MOVEMENT_HEADER, [
            movement("05/01/2024", "Transferência - Liquidação", "ABCD3", 10, 100.0),
            movement("05/01/2024", "Grupamento", "ABCD3", 1),
            movement("05/01/2024", "Dividendo", "ABCD3", 10, 5.0, side="Debito"),
        ]))
        self.assertEqual(statement.rows, [])
        self.assertEqual(sum(statement.ignored.values()), 3)

    def test_invalid_files(self):
        for file in (BytesIO(b"nada"), workbook(["Coluna"], [["valor"]])):
            with self.assertRaises(StatementError):
                read_statement(file)


class B3ImportTests(PortfolioMixin, APITestCase):
    def setUp(self):
        self.user, self.connection = self.make_user()
        self.client.force_authenticate(self.user)
        self.asset = self.make_investment(self.connection, code="ABCD3", quantity=D("15"), current_balance=D("300"))
        # A Pluggy só conhece a compra mais recente.
        self.recent = self.move(self.asset, Type.BUY, 30, D("100"), D("5"))
        self.recent_day = self.recent.trade_date.strftime("%d/%m/%Y")
        self.old = trade("05/01/2024", "Compra", "ABCD3", 10, 15.0)

    def send(self, header, rows, status=200, **data):
        file = SimpleUploadedFile("extrato.xlsx", workbook(header, rows).read())
        response = self.client.post(
            "/api/v1/investments/import/b3/", {"file": file, "connection": self.connection.id, **data}, format="multipart",
        )
        self.assertEqual(response.status_code, status, response.data)
        return response.data

    def net_invested(self):
        return build_profitability(self.user, investment=self.asset)["net_invested"]

    def test_preview_saves_nothing_and_matches_the_import(self):
        rows = [self.old, trade(self.recent_day, "Compra", "ABCD3", 5, 20.0)]
        preview = self.send(TRADE_HEADER, rows)
        self.assertEqual(InvestmentTransaction.objects.count(), 1)
        self.assertIsNone(self.net_invested())

        result = self.send(TRADE_HEADER, rows, confirm=True)
        self.assertEqual(preview["assets"], result["assets"])
        asset = result["assets"][0]
        self.assertEqual((asset["imported"], asset["covered"], asset["complete"]), (1, 1, True))
        self.assertEqual(asset["net_invested"], "250.00")
        self.assertEqual(self.net_invested(), D("250"))
        self.assertEqual(PortfolioCashFlow.objects.count(), 2)

        again = self.send(TRADE_HEADER, rows, confirm=True)
        self.assertEqual((again["imported"], again["assets"][0]["repeated"]), (0, 1))
        self.assertEqual(InvestmentTransaction.objects.count(), 2)

    def test_bonus_shares_and_old_income(self):
        self.send(TRADE_HEADER, [trade("05/01/2024", "Compra", "ABCD3", 8, 15.0)], confirm=True)
        result = self.send(MOVEMENT_HEADER, [
            movement("10/02/2024", "Bonificação em Ativos", "ABCD3", 2.4, 24.0, price=10.0),
            movement("12/02/2024", "Fração em Ativos", "ABCD3", 0.4, side="Debito"),
            movement("01/03/2024", "Dividendo", "ABCD3", 10, 7.5),
            movement(self.recent_day, "Dividendo", "ABCD3", 15, 9.0),  # período coberto pela Pluggy
        ], confirm=True)
        self.assertEqual((result["imported"], result["assets"][0]["complete"]), (3, True))
        data = build_profitability(self.user, investment=self.asset)
        self.assertEqual((data["net_invested"], data["income"]["received_in_cash"]), (D("220"), D("7.5")))

    def test_complete_history_is_never_broken(self):
        self.asset.quantity = D("5")
        self.asset.save()
        result = self.send(TRADE_HEADER, [self.old], confirm=True)
        self.assertTrue(result["assets"][0]["kept_original"])
        self.assertEqual((result["imported"], self.net_invested()), (0, D("100")))

    def test_divergence_unmatched_and_broker_filter(self):
        rows = [
            trade(self.recent_day, "Compra", "ABCD3", 7, 20.0), trade("05/01/2024", "Compra", "WXYZ3", 1, 10.0),
            trade("05/01/2024", "Compra", "ABCD3", 10, 15.0, broker="CORRETORA B"),
        ]
        result = self.send(TRADE_HEADER, rows)
        self.assertEqual((len(result["divergences"]), result["unmatched"]), (1, ["WXYZ3"]))
        self.assertEqual(result["institutions"], ["CORRETORA A", "CORRETORA B"])
        self.assertEqual(self.send(TRADE_HEADER, rows, institutions=["CORRETORA A"])["imported"], 0)

    def test_pluggy_replaces_imported_rows_when_it_reports_them(self):
        self.send(TRADE_HEADER, [self.old], confirm=True)
        drop_superseded(self.connection)
        self.assertEqual(InvestmentTransaction.objects.count(), 2)
        InvestmentTransaction.objects.create(
            investment=self.asset, external_id="pluggy-antiga", transaction_type=Type.BUY, direction="CREDIT",
            trade_date=date(2024, 1, 5), quantity=D("10"), amount=D("150"),
        )
        drop_superseded(self.connection)
        self.assertEqual(InvestmentTransaction.objects.filter(external_id__startswith="b3:").count(), 0)
        self.assertEqual(self.net_invested(), D("250"))

    def test_rejects_bad_files_and_other_users_connections(self):
        self.send(["Coluna"], [["valor"]], status=400)
        _, other = self.make_user("bia")
        self.send(TRADE_HEADER, [self.old], status=404, connection=other.id)
        self.client.force_authenticate(None)
        self.send(TRADE_HEADER, [self.old], status=401)
