"""Composição da carteira: lê o banco, monta os insumos e chama ``profitability``."""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db.models import Prefetch
from django.utils import timezone

from ..models import Investment, InvestmentSnapshot, InvestmentTransaction, PortfolioCashFlow, PortfolioSnapshot
from .cash_flows import (
    cash_amount, derive_external_flows, is_cash_income, is_flow, is_reinvested, signed_flow,
)
from .classification import INCOME_TYPES
from .profitability import (
    Movement, Position, Result, quantities_match, simple_return, time_weighted_return, xirr,
)

Type = InvestmentTransaction.Type
Direction = InvestmentTransaction.Direction
ZERO = Decimal("0")
BASE_CURRENCY = "BRL"
PERIODS = ("month", "year", "12m", "total")
METHODS = ("simple", "twr", "xirr")
# Classe de ativo -> tipos da Pluggy. ETF é negociado em bolsa e entra em renda variável.
ASSET_CLASSES = {
    "variable_income": ("EQUITY", "ETF"),
    "fixed_income": ("FIXED_INCOME",),
    "funds": ("MUTUAL_FUND",),
    "retirement": ("SECURITY",),
    "coe": ("COE",),
    "other": ("OTHER", ""),
}

REASONS = {
    "no_investments": "Nenhum investimento sincronizado.",
    "missing_balance": "A instituição não informou o saldo de algum investimento.",
    "insufficient_data": "Dados insuficientes para o cálculo.",
    "incomplete_history": "O histórico de movimentações da instituição não explica a posição atual.",
    "non_positive_capital": "O capital líquido investido é zero ou negativo.",
    "insufficient_snapshots": "Ainda não há snapshots diários suficientes.",
    "no_baseline_snapshot": "Não há snapshot próximo ao início do período.",
    "missing_amount": "Há movimentação sem valor informado no período.",
    "missing_valuation_at_flow": "Falta o saldo do dia de um aporte, retirada, compra ou venda.",
    "unknown_reference_date": "A data de referência do saldo não foi informada.",
    "unexplained_position_change": "Uma posição mudou sem movimentação correspondente.",
    "unresolved_transfer": "Há transferência que não pôde ser confirmada como interna.",
    "invalid_subperiod": "Um subperíodo produziu resultado inválido.",
    "insufficient_flows": "Não há fluxos suficientes em datas diferentes.",
    "no_sign_change": "O cálculo exige ao menos um fluxo negativo e um positivo.",
    "no_convergence": "O cálculo não convergiu para uma taxa válida.",
    "multiple_solutions": "Os fluxos admitem mais de uma taxa; o resultado seria ambíguo.",
}
WARNINGS = {
    "stale_balances": "Há saldos desatualizados.",
    "unknown_reference_date": "Há saldos sem data de referência informada pela instituição.",
    "missing_balance": "Há investimentos sem saldo informado.",
    "unsupported_currency": "Investimentos em moeda diferente de BRL não entram nos totais (sem cotação de câmbio).",
    "position_not_reported": "Há posições que a Pluggy deixou de informar; elas não entram no saldo.",
    "incomplete_history": "O histórico de movimentações está incompleto; rendimentos e lucro realizado podem estar parciais.",
    "missing_amount": "Há movimentações sem valor informado.",
    "provider_cost_basis": "Capital investido baseado no valor original informado pela instituição.",
    "twr_partial_coverage": "O TWR cobre apenas o período com snapshots diários.",
    "xirr_short_period": "XIRR é uma taxa anualizada; em períodos curtos ela amplifica a variação.",
}


def portfolio_today():
    return timezone.localdate(timezone=ZoneInfo(settings.INVESTMENTS_TIME_ZONE))


def period_start(period, today):
    if period == "month":
        return today.replace(day=1)
    if period == "year":
        return today.replace(month=1, day=1)
    if period == "12m":
        try:
            return today.replace(year=today.year - 1)
        except ValueError:  # 29 de fevereiro
            return today.replace(year=today.year - 1, day=28)
    return None


@dataclass
class Book:
    """Custo médio e lucro realizado reconstruídos das movimentações."""

    complete: bool
    cost: Decimal | None = None
    realized: list = field(default_factory=list)  # [(data, valor)]
    first_date: date | None = None

    def realized_since(self, start=None):
        if not self.complete:
            return None
        return sum((value for day, value in self.realized if start is None or day >= start), ZERO)


def build_book(investment, transactions):
    """Só é completo se as quantidades movimentadas explicarem a posição atual."""
    incomplete = Book(complete=False)
    relevant = [item for item in transactions if is_flow(item) or item.quantity]
    # Compras antes de vendas no mesmo dia: a API não garante a hora da operação.
    relevant.sort(key=lambda item: (item.trade_date, item.transaction_type != Type.BUY, item.id))
    quantity = cost = ZERO
    realized = []
    for item in relevant:
        kind, amount = item.transaction_type, cash_amount(item)
        if kind == Type.INTERNAL_TRANSFER or (is_flow(item) and amount is None):
            return incomplete
        if kind in (Type.BUY, Type.SELL) and not item.quantity:
            return incomplete
        units = abs(item.quantity or ZERO)
        if kind == Type.BUY:
            quantity += units
            cost += amount
        elif kind == Type.SELL:
            if units > quantity and not quantities_match(units, quantity):
                return incomplete
            cost_sold = cost * min(units / quantity, Decimal("1")) if quantity else ZERO
            realized.append((item.trade_date, amount - cost_sold))
            quantity = max(quantity - units, ZERO)
            cost -= cost_sold
        elif kind == Type.AMORTIZATION and is_flow(item):
            # Devolução de principal reduz o custo; o que exceder o custo é ganho.
            if amount > cost:
                realized.append((item.trade_date, amount - cost))
            cost = max(cost - amount, ZERO)
        elif kind in (Type.TAX, Type.FEE):
            quantity -= units if item.direction == Direction.DEBIT else ZERO
        elif is_reinvested(item):
            quantity += units
        elif kind == Type.OTHER and item.direction == Direction.DEBIT:
            # Ex.: fração retirada da posição após bonificação ou desdobro.
            quantity = max(quantity - units, ZERO)

    closed = not investment.is_reported or investment.current_balance == 0
    expected = ZERO if closed else investment.quantity
    if expected is None or not quantities_match(quantity, expected):
        return incomplete
    if not relevant and investment.current_balance:
        return incomplete
    return Book(True, cost, realized, min((item.trade_date for item in transactions), default=None))


@dataclass
class Portfolio:
    today: date
    single: bool
    investments: list  # todos os visíveis na moeda base
    transactions: dict  # {investment_id: [até hoje]}
    pending: list  # movimentações com data futura
    books: dict
    included: list  # posições com valor conhecido (ativas ou comprovadamente encerradas)
    warnings: set
    asset_class: str | None = None

    @property
    def active(self):
        return [item for item in self.included if item.is_reported]

    @property
    def balance(self):
        if not self.active or "missing_balance" in self.warnings:
            return None
        return sum((item.current_balance for item in self.active), ZERO)

    @property
    def balance_reason(self):
        return "missing_balance" if "missing_balance" in self.warnings else "no_investments"

    @property
    def reference_date(self):
        dates = [item.reference_date for item in self.active if item.current_balance]
        return min(dates) if dates and all(dates) else None

    @property
    def complete(self):
        return bool(self.investments) and len(self.included) == len(self.investments) and all(
            self.books[item.id].complete for item in self.included
        )

    def value_of(self, investment):
        return investment.current_balance if investment.is_reported else ZERO


def visible_investments(user):
    return Investment.objects.filter(user=user).exclude(connection__status="disconnected")


def is_stale(investment, today):
    limit = today - timedelta(days=settings.INVESTMENTS_STALE_AFTER_DAYS)
    if not investment.current_balance:
        return False
    if investment.reference_date and investment.reference_date < limit:
        return True
    return investment.last_synced_at is None or investment.last_synced_at < timezone.now() - timedelta(
        days=settings.INVESTMENTS_STALE_AFTER_DAYS
    )


def load_portfolio(user, investment=None, today=None, asset_class=None):
    today = today or portfolio_today()
    queryset = visible_investments(user)
    if investment is not None:
        queryset = queryset.filter(id=investment.id)
    elif asset_class:
        queryset = queryset.filter(type__in=ASSET_CLASSES[asset_class])
    every = list(queryset.defer("raw_data").prefetch_related(
        Prefetch("transactions", InvestmentTransaction.objects.defer("raw_data").order_by("trade_date", "id"))
    ))
    warnings = set()
    # Um ativo isolado pode ser analisado na própria moeda; a carteira não soma moedas diferentes.
    items = every if investment is not None else [item for item in every if item.currency_code == BASE_CURRENCY]
    if len(items) < len(every):
        warnings.add("unsupported_currency")

    transactions, pending, books, included = {}, [], {}, []
    for item in items:
        history = list(item.transactions.all())
        transactions[item.id] = [entry for entry in history if entry.trade_date <= today]
        pending += [entry for entry in history if entry.trade_date > today]
        book = books[item.id] = build_book(item, transactions[item.id])
        if item.is_reported and item.current_balance is None:
            warnings.add("missing_balance")
            continue
        if not item.is_reported and not book.complete:
            warnings.add("position_not_reported")
            continue
        included.append(item)
        if not book.complete:
            warnings.add("incomplete_history")
        if is_stale(item, today) and item.is_reported:
            warnings.add("stale_balances")
        if item.is_reported and item.current_balance and item.reference_date is None:
            warnings.add("unknown_reference_date")
        if any((is_flow(entry) or entry.transaction_type in INCOME_TYPES) and cash_amount(entry) is None
               for entry in transactions[item.id]):
            warnings.add("missing_amount")
    return Portfolio(
        today, investment is not None, items, transactions, pending, books, included, warnings, asset_class,
    )


# --------------------------------------------------------------------- rendimentos

INCOME_KEYS = {
    Type.DIVIDEND: "dividends", Type.INTEREST: "interest", Type.COUPON: "coupons",
    Type.OTHER_INCOME: "other", Type.AMORTIZATION: "amortizations",
}


def income_breakdown(portfolio, start=None):
    """Rendimentos por natureza. Amortização é listada, mas não soma como rendimento."""
    def empty():
        return dict.fromkeys(INCOME_KEYS.values(), ZERO)

    totals, months = empty(), defaultdict(empty)
    received = reinvested = pending = ZERO
    for entries in portfolio.transactions.values():
        for entry in entries:
            key = INCOME_KEYS.get(entry.transaction_type)
            amount = cash_amount(entry)
            if key is None or amount is None or (start and entry.trade_date < start):
                continue
            totals[key] += amount
            months[entry.trade_date.strftime("%Y-%m")][key] += amount
            if entry.transaction_type == Type.AMORTIZATION:
                continue
            if is_reinvested(entry):
                reinvested += amount
            else:
                received += amount
    for entry in portfolio.pending:
        if entry.transaction_type in INCOME_TYPES:
            pending += cash_amount(entry) or ZERO
    return {
        **totals, "received_in_cash": received, "reinvested": reinvested,
        "total": received + reinvested, "pending": pending,
        "history": [{"month": month, **values} for month, values in sorted(months.items())],
    }


def cash_incomes(portfolio, investment):
    return [
        Movement(entry.trade_date, cash_amount(entry))
        for entry in portfolio.transactions[investment.id] if is_cash_income(entry)
    ]


def asset_flows(portfolio, investment):
    return [
        Movement(entry.trade_date, signed_flow(entry))
        for entry in portfolio.transactions[investment.id] if is_flow(entry)
    ]


def quantity_changes(portfolio, investment):
    result = []
    for entry in portfolio.transactions[investment.id]:
        kind = entry.transaction_type
        if kind in (Type.BUY, Type.SELL, Type.INTERNAL_TRANSFER) or entry.quantity:
            units = None if entry.quantity is None else abs(entry.quantity)
            if units is not None and kind in INCOME_KEYS and not is_reinvested(entry):
                continue  # provento pago informa a quantidade-base, não altera a posição
            leaving = kind == Type.SELL or (kind != Type.BUY and entry.direction == Direction.DEBIT)
            result.append(Movement(entry.trade_date, None, -units if leaving and units is not None else units))
    return result


def transfers_problem(portfolio, start=None):
    """Transferência só é interna se entradas e saídas do dia se anularem dentro da carteira."""
    days = defaultdict(lambda: ZERO)
    for investment in portfolio.included:
        for entry in portfolio.transactions[investment.id]:
            if entry.transaction_type != Type.INTERNAL_TRANSFER or (start and entry.trade_date < start):
                continue
            amount = signed_flow(entry)
            if amount is None:
                return "missing_amount"
            days[entry.trade_date] += amount
    return "unresolved_transfer" if not portfolio.single and any(days.values()) else None


# ------------------------------------------------------------------------- insumos


@dataclass
class Inputs:
    """Insumos de um período: saldo inicial, fluxos e rendimentos posteriores a ele."""

    reason: str | None = None
    source: str | None = None
    opening: Decimal = ZERO
    opening_date: date | None = None
    flows: list = field(default_factory=list)
    incomes: list = field(default_factory=list)

    @property
    def net_flow(self):
        return sum((item.amount for item in self.flows), ZERO)

    @property
    def net_invested(self):
        return None if self.reason else self.opening + self.net_flow


def external_flows(portfolio, start=None):
    """Aportes (+) e retiradas (-) que cruzaram o perímetro analisado.

    Para uma classe, a compensação é refeita só com os ativos dela: vender um CDB para comprar
    ações é troca interna na carteira, mas é aporte do ponto de vista da renda variável.
    """
    if portfolio.asset_class:
        connections = defaultdict(list)
        for item in portfolio.included:
            connections[item.connection_id] += portfolio.transactions[item.id]
        rows = [
            (entry.trade_date, flow_type, amount)
            for entries in connections.values()
            for entry, flow_type, amount in derive_external_flows(entries).values()
        ]
    else:
        rows = PortfolioCashFlow.objects.filter(
            investment__in=portfolio.included, occurred_at__lte=portfolio.today,
        ).values_list("occurred_at", "flow_type", "amount")
    return [
        Movement(day, amount if flow_type == PortfolioCashFlow.FlowType.CONTRIBUTION else -amount)
        for day, flow_type, amount in rows if start is None or day >= start
    ]


def total_inputs(portfolio):
    problem = transfers_problem(portfolio)
    if not portfolio.complete or problem:
        return Inputs(reason=problem or "incomplete_history")
    if portfolio.single:
        flows = asset_flows(portfolio, portfolio.included[0])
    else:
        flows = external_flows(portfolio)
    incomes = [income for item in portfolio.included for income in cash_incomes(portfolio, item)]
    if any(item.amount is None for item in flows + incomes):
        return Inputs(reason="missing_amount")
    return Inputs(source="transactions", flows=flows, incomes=incomes)


def find_baseline(user, start):
    """Snapshot do fechamento anterior ao período, sem aceitar um antigo demais."""
    last_day = start - timedelta(days=1)
    return PortfolioSnapshot.objects.filter(
        user=user, snapshot_date__lte=last_day,
        snapshot_date__gte=last_day - timedelta(days=settings.INVESTMENTS_STALE_AFTER_DAYS),
    ).order_by("-snapshot_date").first()


def period_inputs(portfolio, start, baseline):
    problem = transfers_problem(portfolio, start)
    if problem:
        return Inputs(reason=problem)
    positions = {}
    if baseline:
        positions = {item.investment_id: item for item in baseline.positions.all()}
    result = Inputs(source="snapshot" if positions else "transactions",
                    opening_date=baseline.snapshot_date if baseline else None)
    for investment in portfolio.included:
        position = positions.get(investment.id)
        if position:
            result.opening += position.balance
            after = position.reference_date or baseline.snapshot_date
            if position.balance == 0:
                after = baseline.snapshot_date
        else:
            book = portfolio.books[investment.id]
            if not book.complete or (book.first_date and book.first_date < start):
                return Inputs(reason="no_baseline_snapshot")
            after = start - timedelta(days=1)
        # Movimentação posterior à data do saldo ainda não está refletida nele.
        until = portfolio.today
        if portfolio.value_of(investment) and investment.reference_date:
            until = investment.reference_date
        result.flows += [item for item in asset_flows(portfolio, investment) if after < item.date <= until]
        result.incomes += [item for item in cash_incomes(portfolio, investment) if after < item.date <= until]
    if any(item.amount is None for item in result.flows + result.incomes):
        return Inputs(reason="missing_amount")
    return result


# ------------------------------------------------------------------------- métodos


def compute_twr(user, portfolio, start, baseline):
    snapshots = PortfolioSnapshot.objects.filter(user=user, snapshot_date__lte=portfolio.today)
    if baseline:
        snapshots = snapshots.filter(snapshot_date__gte=baseline.snapshot_date)
    elif start:
        first_dates = [portfolio.books[item.id].first_date for item in portfolio.included]
        if not portfolio.complete or any(day and day < start for day in first_dates):
            return Result(reason="no_baseline_snapshot")
        snapshots = snapshots.filter(snapshot_date__gte=start)

    ids = [item.id for item in portfolio.included]
    grouped = {}
    rows = InvestmentSnapshot.objects.filter(
        portfolio_snapshot__in=snapshots, investment_id__in=ids,
    ).order_by("portfolio_snapshot__snapshot_date").values_list(
        "portfolio_snapshot__snapshot_date", "investment_id", "balance", "reference_date", "quantity",
    )
    for day, asset, balance, reference, quantity in rows:
        grouped.setdefault(day, {})[asset] = Position(balance, reference, quantity)
    return time_weighted_return(
        list(grouped.items()),
        {item.id: asset_flows(portfolio, item) for item in portfolio.included},
        {item.id: cash_incomes(portfolio, item) for item in portfolio.included},
        {item.id: quantity_changes(portfolio, item) for item in portfolio.included},
    )


def compute_xirr(portfolio, inputs, balance):
    if inputs.reason:
        return Result(reason=inputs.reason)
    flows = [(item.date, -item.amount) for item in inputs.flows]
    flows += [(item.date, item.amount) for item in inputs.incomes]
    if inputs.opening:
        flows.append((inputs.opening_date, -inputs.opening))
    if balance:
        end = portfolio.reference_date or portfolio.today
        flows.append((max([end, *(day for day, _ in flows)]), balance))
    return xirr(flows)


def capital_position(portfolio, inputs=None):
    """Capital, lucro realizado e ganho não realizado da posição atual (desde o início)."""
    inputs = inputs or total_inputs(portfolio)
    holding = [item for item in portfolio.active if item.current_balance]
    net_invested, source, reason = inputs.net_invested, inputs.source, inputs.reason
    if net_invested is None and holding and all(item.invested_amount is not None for item in holding):
        # Dado informado pela instituição, não uma estimativa; a origem vai na resposta.
        net_invested = sum((item.invested_amount for item in holding), ZERO)
        source, reason = "provider", None

    unrealized = ZERO
    for item in holding:
        book = portfolio.books[item.id]
        if book.complete:
            unrealized += item.current_balance - book.cost
        elif item.amount_profit is not None:
            unrealized += item.amount_profit
        elif item.invested_amount is not None:
            unrealized += item.current_balance - item.invested_amount
        else:
            unrealized = None
            break
    if portfolio.balance is None:
        unrealized = None
    return {"net_invested": net_invested, "source": source, "reason": reason, "unrealized": unrealized}


def realized_profit(portfolio, start=None):
    if not portfolio.complete:
        return None
    return sum((portfolio.books[item.id].realized_since(start) for item in portfolio.included), ZERO)


def _method(result, **extra):
    return {
        "value": result.value, "available": result.available, "reason": result.reason,
        "message": REASONS.get(result.reason), "start_date": result.start_date, "end_date": result.end_date, **extra,
    }


def data_quality(portfolio, warnings, complete):
    if portfolio.balance is None:
        status = "unavailable"
    elif "stale_balances" in warnings:
        status = "stale"
    else:
        status = "ok" if complete else "partial"
    return {
        "available": portfolio.balance is not None,
        "status": status,
        "is_stale": "stale_balances" in warnings,
        "reason": portfolio.balance_reason if portfolio.balance is None else None,
        "message": REASONS[portfolio.balance_reason] if portfolio.balance is None else None,
        "warnings": [{"code": code, "message": WARNINGS[code]} for code in sorted(warnings)],
    }


def build_profitability(user, period="total", methods=METHODS, investment=None, asset_class=None):
    portfolio = load_portfolio(user, investment, asset_class=asset_class)
    start = period_start(period, portfolio.today)
    warnings = set(portfolio.warnings)
    balance = portfolio.balance
    baseline = find_baseline(user, start) if start else None

    since_inception = total_inputs(portfolio)
    capital = capital_position(portfolio, since_inception)
    if start:
        inputs = period_inputs(portfolio, start, baseline)
        net_invested, source, reason = inputs.net_invested, inputs.source, inputs.reason
    else:
        inputs = since_inception
        net_invested, source, reason = capital["net_invested"], capital["source"], capital["reason"]
    if source == "provider":
        warnings.add("provider_cost_basis")

    income = income_breakdown(portfolio, start)
    total_profit = valuation_gain = None
    if balance is not None and not inputs.reason:
        paid = sum((item.amount for item in inputs.incomes), ZERO)
        total_profit = balance - inputs.net_invested + paid
        # Rendimento reinvestido já está no saldo: sai da valorização, não soma ao lucro.
        valuation_gain = balance - inputs.net_invested - income["reinvested"]

    results = {}
    if "simple" in methods:
        if balance is None or reason:
            simple = Result(reason=portfolio.balance_reason if balance is None else reason)
            with_income = None
        else:
            simple = simple_return(balance, net_invested)
            with_income = None if inputs.reason else simple_return(balance + paid, net_invested).value
        simple.start_date, simple.end_date = start, portfolio.reference_date
        results["simple"] = _method(simple, value_with_income=with_income)
    if "twr" in methods:
        twr = compute_twr(user, portfolio, start, baseline) if portfolio.included else Result(reason="no_investments")
        if twr.available and not baseline:
            warnings.add("twr_partial_coverage")
        results["twr"] = _method(twr, series=[{"date": day, "value": value} for day, value in twr.series])
    if "xirr" in methods:
        rate = Result(reason=portfolio.balance_reason) if balance is None else compute_xirr(portfolio, inputs, balance)
        if rate.available and (rate.end_date - rate.start_date).days < 90:
            warnings.add("xirr_short_period")
        results["xirr"] = _method(rate)

    external = [flow.amount for flow in external_flows(portfolio, start)]

    return {
        "period": period,
        "investment_id": investment.id if investment else None,
        "asset_class": portfolio.asset_class,
        "currency_code": investment.currency_code if investment else BASE_CURRENCY,
        "start_date": start,
        "end_date": portfolio.today,
        "reference_date": portfolio.reference_date,
        "current_balance": balance,
        "opening_balance": inputs.opening if start and not inputs.reason else None,
        "net_invested": net_invested,
        "net_invested_source": source,
        "external_contributions": sum((amount for amount in external if amount > 0), ZERO),
        "external_withdrawals": -sum((amount for amount in external if amount < 0), ZERO),
        "realized_profit": realized_profit(portfolio, start),
        "unrealized_profit": capital["unrealized"],
        "valuation_gain": valuation_gain,
        "total_profit": total_profit,
        "income": income,
        "methods": results,
        "data_quality": data_quality(portfolio, warnings, all(item["available"] for item in results.values())),
    }


def investment_metrics(portfolio, investment):
    """Resumo por ativo para a listagem, a partir de uma carteira já carregada."""
    book = portfolio.books.get(investment.id)
    single = Portfolio(
        portfolio.today, True, [investment], portfolio.transactions, [], portfolio.books,
        [investment] if investment in portfolio.included else [], set(),
    )
    if book is None or not single.included or not investment.is_reported:
        return {"net_invested": None, "profit": None, "simple_return": None, "is_stale": False}
    capital = capital_position(single)
    result = simple_return(investment.current_balance, capital["net_invested"])
    return {
        "net_invested": capital["net_invested"],
        "profit": None if capital["net_invested"] is None else investment.current_balance - capital["net_invested"],
        "simple_return": result.value,
        "is_stale": is_stale(investment, portfolio.today),
    }


def build_summary(user):
    portfolio = load_portfolio(user)
    capital = capital_position(portfolio)
    allocation = defaultdict(lambda: ZERO)
    for item in portfolio.active:
        allocation[item.type or "OTHER"] += item.current_balance
    synced = [item.last_synced_at for item in portfolio.investments if item.last_synced_at]
    simple = simple_return(portfolio.balance, capital["net_invested"])
    return {
        "currency_code": BASE_CURRENCY,
        "current_balance": portfolio.balance,
        "net_invested": capital["net_invested"],
        "net_invested_source": capital["source"],
        "realized_profit": realized_profit(portfolio),
        "unrealized_profit": capital["unrealized"],
        "simple_return": simple.value,
        "income": income_breakdown(portfolio),
        "allocation": [
            {"type": kind, "balance": value, "percentage": (value / portfolio.balance * 100).quantize(Decimal("0.01"))}
            for kind, value in sorted(allocation.items(), key=lambda pair: -pair[1])
            if portfolio.balance and value > 0
        ],
        "investments_count": len([item for item in portfolio.active if item.current_balance]),
        "reference_date": portfolio.reference_date,
        "last_synced_at": min(synced) if synced else None,
        "data_quality": data_quality(portfolio, portfolio.warnings, simple.available),
    }
