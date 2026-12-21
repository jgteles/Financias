"""Completa o histórico da Pluggy com os extratos da B3.

A Pluggy é a fonte principal; a B3 só preenche o que ela não tem:

* compras, vendas e eventos em ativos: entram se a Pluggy não tiver o mesmo tipo no mesmo dia e ativo;
* proventos: entram só antes da primeira movimentação que a Pluggy informou para a conexão, porque
  as duas fontes podem datar o mesmo pagamento de forma diferente.
"""
from collections import defaultdict
from decimal import Decimal

from django.db import transaction
from django.db.models import Min

from apps.banking.models import BankingConnection

from ..models import InvestmentTransaction
from .cash_flows import rebuild_connection_cash_flows, signed_flow, is_flow
from .portfolio import build_book, portfolio_today
from .profitability import quantities_match
from .snapshots import capture_portfolio_snapshot

Type = InvestmentTransaction.Type
Direction = InvestmentTransaction.Direction
ZERO = Decimal("0")
B3_PREFIX = "b3:"
DAILY_TYPES = (Type.BUY, Type.SELL, Type.OTHER)


def b3_transactions(connection):
    return InvestmentTransaction.objects.filter(
        investment__connection=connection, external_id__startswith=B3_PREFIX,
    )


class Coverage:
    """O que a Pluggy já informou para a conexão."""

    def __init__(self, connection):
        official = InvestmentTransaction.objects.filter(investment__connection=connection).exclude(
            external_id__startswith=B3_PREFIX
        )
        self.start = official.aggregate(day=Min("trade_date"))["day"]
        self.totals = defaultdict(lambda: ZERO)
        rows = official.filter(transaction_type__in=DAILY_TYPES).values_list(
            "investment_id", "trade_date", "transaction_type", "quantity",
        )
        for investment_id, day, kind, quantity in rows:
            self.totals[(investment_id, day, kind)] += abs(quantity or ZERO)

    def includes(self, investment_id, item):
        if item.transaction_type in DAILY_TYPES:
            return (investment_id, item.trade_date, item.transaction_type) in self.totals
        return self.start is not None and item.trade_date >= self.start


def drop_superseded(connection):
    """Remove o que veio da B3 e a Pluggy passou a informar. Chamar em transação, após sincronizar."""
    coverage = Coverage(connection)
    stale = [item.id for item in b3_transactions(connection) if coverage.includes(item.investment_id, item)]
    InvestmentTransaction.objects.filter(id__in=stale).delete()


def history(investment):
    return list(investment.transactions.filter(trade_date__lte=portfolio_today()).order_by("trade_date", "id"))


def explained_quantity(transactions):
    total = ZERO
    for item in transactions:
        if item.transaction_type in DAILY_TYPES and item.quantity:
            total += abs(item.quantity) * (-1 if item.direction == Direction.DEBIT else 1)
    return total


def find_divergences(investment, rows, coverage):
    """Dias em que as duas fontes têm a operação, mas com quantidades diferentes."""
    totals = defaultdict(lambda: ZERO)
    for row in rows:
        if row.transaction_type in (Type.BUY, Type.SELL):
            totals[(investment.id, row.trade_date, row.transaction_type)] += row.quantity
    return [
        {"code": investment.code, "date": key[1], "type": key[2], "b3_quantity": total,
         "pluggy_quantity": coverage.totals[key]}
        for key, total in totals.items() if key in coverage.totals and not quantities_match(total, coverage.totals[key])
    ]


def import_asset(investment, rows, coverage):
    before = history(investment)
    was_complete = build_book(investment, before).complete
    known = {item.external_id for item in before}
    covered = [row for row in rows if coverage.includes(investment.id, row)]
    missing = [row for row in rows if not coverage.includes(investment.id, row)]
    new = [row for row in missing if B3_PREFIX + row.external_id not in known]
    InvestmentTransaction.objects.bulk_create([
        InvestmentTransaction(
            investment=investment, external_id=B3_PREFIX + row.external_id, transaction_type=row.transaction_type,
            direction=row.direction, description=f"{row.description} (extrato B3)", trade_date=row.trade_date,
            quantity=row.quantity, unit_value=row.unit_value, amount=row.amount,
            currency_code=investment.currency_code, raw_data={"source": "b3", "institution": row.institution},
        ) for row in new
    ])
    after = history(investment)
    book = build_book(investment, after)
    kept = was_complete and not book.complete
    if kept:
        # O histórico já fechava com a posição: o extrato só o tornaria inconsistente.
        investment.transactions.filter(external_id__in=[B3_PREFIX + row.external_id for row in new]).delete()
        after, book = before, build_book(investment, before)
    return {
        "code": investment.code, "name": investment.name, "imported": 0 if kept else len(new),
        "covered": len(covered), "repeated": len(missing) - len(new), "kept_original": kept,
        "position": investment.quantity, "explained_quantity": explained_quantity(after),
        "was_complete": was_complete, "complete": book.complete,
        "net_invested": sum((signed_flow(item) for item in after if is_flow(item)), ZERO) if book.complete else None,
    }


def import_statement(connection, statement, institutions=(), confirm=False):
    """Importa o extrato. Sem ``confirm``, calcula o mesmo resultado e desfaz a gravação."""
    selected = [row for row in statement.rows if not institutions or row.institution in institutions]
    by_code = defaultdict(list)
    for row in selected:
        by_code[row.code].append(row)

    with transaction.atomic():
        # Mesma trava da sincronização: as duas não gravam ao mesmo tempo.
        connection = BankingConnection.objects.select_for_update().get(pk=connection.pk)
        positions = defaultdict(list)
        for investment in connection.investments.filter(is_reported=True).exclude(code="").defer("raw_data"):
            positions[investment.code.strip().upper()].append(investment)
        coverage = Coverage(connection)
        assets, divergences, unmatched = [], [], []
        for code, rows in sorted(by_code.items()):
            if len(positions.get(code, [])) != 1:
                unmatched.append(code)
                continue
            investment = positions[code][0]
            divergences += find_divergences(investment, rows, coverage)
            assets.append(import_asset(investment, rows, coverage))
        rebuild_connection_cash_flows(connection)
        if not confirm:
            transaction.set_rollback(True)

    imported = sum(item["imported"] for item in assets)
    if confirm and imported and connection.status != BankingConnection.Status.DISCONNECTED:
        capture_portfolio_snapshot(connection.user)
    days = [row.trade_date for row in selected]
    return {
        "confirmed": confirm, "kind": statement.kind, "imported": imported,
        "start_date": min(days, default=None), "end_date": max(days, default=None),
        "institutions": sorted({row.institution for row in statement.rows if row.institution}),
        "assets": assets, "divergences": divergences, "unmatched": unmatched,
        "ignored": [{"label": label, "count": count} for label, count in statement.ignored.most_common()],
    }
