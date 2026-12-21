"""Fluxos de caixa dos investimentos.

Perímetro da carteira: o conjunto de posições informadas pela Pluggy. O caixa da corretora
fica fora dele. Por isso:

* no nível do ativo, toda compra entra e toda venda ou amortização sai da posição;
* no nível da carteira, compras e vendas do mesmo dia e da mesma conexão se compensam (troca
  de ativos). Só o excedente é aporte ou retirada externa e gera ``PortfolioCashFlow``.

Amortização paga é devolução de principal: reduz o capital e não é lucro. Rendimentos pagos em
dinheiro não são fluxos de capital; entram no retorno como rendimento.
"""
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from ..models import InvestmentTransaction, PortfolioCashFlow
from .classification import INCOME_TYPES

Type = InvestmentTransaction.Type
Direction = InvestmentTransaction.Direction
FlowType = PortfolioCashFlow.FlowType

ZERO = Decimal("0")
CENT = Decimal("0.01")

INFLOWS = (Type.BUY, Type.EXTERNAL_CONTRIBUTION)
OUTFLOWS = (Type.SELL, Type.EXTERNAL_WITHDRAWAL)


def cash_amount(transaction):
    """Valor que trocou de mãos: líquido quando informado, senão bruto; None se ausente."""
    if transaction.net_amount:
        return abs(transaction.net_amount)
    return None if transaction.amount is None else abs(transaction.amount)


def is_reinvested(transaction):
    return transaction.direction == Direction.CREDIT


def is_flow(transaction):
    """Movimentações que alteram o capital aplicado no ativo."""
    kind = transaction.transaction_type
    if kind == Type.AMORTIZATION:
        return not is_reinvested(transaction)
    return kind in INFLOWS or kind in OUTFLOWS or kind == Type.INTERNAL_TRANSFER


def signed_flow(transaction):
    """Positivo quando entra no ativo, negativo quando sai; None se o valor não foi informado."""
    amount = cash_amount(transaction)
    if amount is None:
        return None
    if transaction.transaction_type == Type.INTERNAL_TRANSFER:
        return amount if transaction.direction == Direction.CREDIT else -amount
    return amount if transaction.transaction_type in INFLOWS else -amount


def is_cash_income(transaction):
    return transaction.transaction_type in INCOME_TYPES and not is_reinvested(transaction)


def _allocate(items, total, external):
    """Distribui o excedente externo proporcionalmente, sem perder centavos."""
    remaining = external
    for index, (transaction, amount) in enumerate(items):
        if index == len(items) - 1:
            share = remaining
        else:
            share = min((amount * external / total).quantize(CENT, ROUND_HALF_UP), remaining)
        remaining -= share
        yield transaction, share


def derive_external_flows(transactions):
    """Retorna {transaction_id: (transaction, flow_type, amount)} para uma única conexão."""
    days = defaultdict(lambda: {FlowType.CONTRIBUTION: [], FlowType.WITHDRAWAL: []})
    result = {}
    for item in transactions:
        if not is_flow(item) or item.transaction_type == Type.INTERNAL_TRANSFER:
            continue
        signed = signed_flow(item)
        if not signed:
            continue
        flow_type = FlowType.CONTRIBUTION if signed > 0 else FlowType.WITHDRAWAL
        if item.transaction_type in (Type.EXTERNAL_CONTRIBUTION, Type.EXTERNAL_WITHDRAWAL):
            result[item.id] = (item, flow_type, abs(signed))
        else:
            days[(item.trade_date, item.currency_code)][flow_type].append((item, abs(signed)))

    for sides in days.values():
        totals = {side: sum((amount for _, amount in items), ZERO) for side, items in sides.items()}
        internal = min(totals.values())
        for side, items in sides.items():
            external = totals[side] - internal
            if external <= 0:
                continue
            for item, share in _allocate(items, totals[side], external):
                if share > 0:
                    result[item.id] = (item, side, share)
    return result


def rebuild_connection_cash_flows(connection):
    """Reconcilia os fluxos derivados com as movimentações. Idempotente; chamar em transação."""
    transactions = (
        InvestmentTransaction.objects.filter(investment__connection=connection)
        .defer("raw_data").order_by("trade_date", "id")
    )
    expected = derive_external_flows(transactions)
    existing = {
        flow.source_transaction_id: flow
        for flow in PortfolioCashFlow.objects.filter(source_transaction__investment__connection=connection)
    }
    to_create, to_update = [], []
    for transaction_id, (item, flow_type, amount) in expected.items():
        values = {
            "user_id": connection.user_id, "investment_id": item.investment_id,
            "flow_type": flow_type, "amount": amount, "occurred_at": item.trade_date,
        }
        flow = existing.pop(transaction_id, None)
        if flow is None:
            to_create.append(PortfolioCashFlow(source_transaction_id=transaction_id, **values))
        elif any(getattr(flow, field) != value for field, value in values.items()):
            for field, value in values.items():
                setattr(flow, field, value)
            to_update.append(flow)
    PortfolioCashFlow.objects.bulk_create(to_create)
    PortfolioCashFlow.objects.bulk_update(to_update, ["user", "investment", "flow_type", "amount", "occurred_at"])
    # O que sobrou deixou de ser externo (ex.: chegou a venda que financiou a compra).
    PortfolioCashFlow.objects.filter(id__in=[flow.id for flow in existing.values()]).delete()
