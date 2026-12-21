"""Cálculos puros de rentabilidade: não acessam banco nem requisição.

Todos devolvem ``Result``; quando não há dados suficientes, ``value`` é None e ``reason`` diz por quê.
Percentuais são expressos em pontos percentuais (10 = 10%).
"""
import math
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

ZERO = Decimal("0")
HUNDRED = Decimal("100")
PERCENT_PLACES = Decimal("0.0001")
QUANTITY_TOLERANCE = Decimal("0.001")
DAYS_IN_YEAR = 365


@dataclass
class Result:
    value: Decimal | None = None
    reason: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    series: list = field(default_factory=list)

    @property
    def available(self):
        return self.value is not None


def percent(ratio):
    return (Decimal(ratio) * HUNDRED).quantize(PERCENT_PLACES)


def quantities_match(left, right):
    return abs(left - right) <= max(abs(left), abs(right), Decimal("1")) * QUANTITY_TOLERANCE


def simple_return(current_value, net_invested):
    if current_value is None or net_invested is None:
        return Result(reason="insufficient_data")
    if net_invested <= 0:
        return Result(reason="non_positive_capital")
    return Result(percent((current_value - net_invested) / net_invested))


# --------------------------------------------------------------------------- TWR


@dataclass(frozen=True)
class Position:
    """Valor de um ativo em um snapshot; reference_date é a data real do saldo."""

    value: Decimal
    reference_date: date | None = None
    quantity: Decimal | None = None


@dataclass(frozen=True)
class Movement:
    """amount: fluxo (+entra/-sai) ou rendimento pago; None quando a fonte não informou."""

    date: date
    amount: Decimal | None
    quantity: Decimal | None = None


def _between(movements, start, end):
    return [item for item in movements if start < item.date <= end]


def _interval_return(day0, positions0, day1, positions1, flows, incomes, quantity_changes):
    """Retorno do subperíodo como (fator, motivo). Fator None = nenhum capital exposto."""
    opening = closing = ZERO
    for asset, old in positions0.items():
        new = positions1.get(asset)
        if new is None:
            # Saiu do perímetro (ex.: conexão removida): sai pelo último valor, sem retorno.
            continue
        start = old.reference_date or day0
        # Posição zerada não tem cotação: vale pela data do snapshot.
        end = day1 if new.value == 0 else (new.reference_date or day1)
        income = _between(incomes.get(asset, []), start, end)
        if any(item.amount is None for item in income):
            return None, "missing_amount"
        closing += sum((item.amount for item in income), ZERO)
        if old.value == 0:
            # Ativo que entra no subperíodo passa a contar a partir da primeira cotação.
            continue

        moved = _between(flows.get(asset, []), start, end)
        if any(item.amount is None for item in moved):
            return None, "missing_amount"
        if moved and new.value != 0 and new.reference_date is None:
            return None, "unknown_reference_date"
        if new.value != 0 and any(item.date != end for item in moved):
            return None, "missing_valuation_at_flow"
        net = sum((item.amount for item in moved), ZERO)
        if new.value == 0 and net >= 0:
            return None, "unexplained_position_change"
        if old.quantity is not None and new.quantity is not None and new.value != 0:
            changes = _between(quantity_changes.get(asset, []), start, end)
            if all(item.quantity is not None for item in changes):
                expected = old.quantity + sum((item.quantity for item in changes), ZERO)
                if not quantities_match(expected, new.quantity):
                    return None, "unexplained_position_change"
        opening += old.value
        closing += new.value - net

    if opening <= 0:
        return None, None
    factor = closing / opening
    return (None, "invalid_subperiod") if factor < 0 else (factor, None)


def time_weighted_return(points, flows=None, incomes=None, quantity_changes=None):
    """TWR encadeado entre snapshots consecutivos.

    ``points``: [(data, {ativo: Position})] em ordem. Fluxos são tratados no fim do dia:
    r = (V1 - fluxos + rendimentos pagos) / V0 - 1. Cada fluxo precisa de uma cotação do próprio
    dia; sem ela o subperíodo (e o TWR) fica indisponível. A conta é feita por ativo, de modo que
    a troca de um ativo por outro se anula e não aparece como aporte nem retirada.
    """
    flows, incomes, quantity_changes = flows or {}, incomes or {}, quantity_changes or {}
    if len(points) < 2:
        return Result(reason="insufficient_snapshots")
    start, end = points[0][0], points[-1][0]
    accumulated = Decimal("1")
    exposed = False
    series = [(start, percent(ZERO))]
    for (day0, positions0), (day1, positions1) in zip(points, points[1:]):
        factor, reason = _interval_return(day0, positions0, day1, positions1, flows, incomes, quantity_changes)
        if reason:
            return Result(reason=reason, start_date=start, end_date=end)
        if factor is not None:
            exposed = True
            accumulated *= factor
        series.append((day1, percent(accumulated - 1)))
    if not exposed:
        return Result(reason="insufficient_data", start_date=start, end_date=end)
    return Result(percent(accumulated - 1), start_date=start, end_date=end, series=series)


# -------------------------------------------------------------------------- XIRR


def xirr(cash_flows):
    """Taxa anual (base 365) que zera o valor presente de [(data, valor)].

    Aportes negativos, retiradas e valor final positivos. Procura mudanças de sinal em
    u = ln(1 + r) e refina por bisseção. Os valores são Decimal; só a raiz usa ponto flutuante.
    """
    by_day = {}
    for day, amount in cash_flows:
        by_day[day] = by_day.get(day, ZERO) + amount
    flows = sorted((day, amount) for day, amount in by_day.items() if amount)
    if len(flows) < 2:
        return Result(reason="insufficient_flows")
    start, end = flows[0][0], flows[-1][0]
    if not (any(amount < 0 for _, amount in flows) and any(amount > 0 for _, amount in flows)):
        return Result(reason="no_sign_change", start_date=start, end_date=end)

    scale = float(max(abs(amount) for _, amount in flows))
    terms = [((day - start).days / DAYS_IN_YEAR, float(amount) / scale) for day, amount in flows]

    def present_value(u):
        # Fatora a maior exponencial para não estourar em prazos longos; o sinal não muda.
        top = max(-u * t for t, _ in terms)
        return math.fsum(amount * math.exp(-u * t - top) for t, amount in terms)

    low, high, steps = -9.2, 13.8, 920  # r entre -99,99% e ~98.000.000% a.a.
    grid = [low + (high - low) * index / steps for index in range(steps + 1)]
    values = [present_value(u) for u in grid]
    roots = [u for u, value in zip(grid, values) if value == 0]
    brackets = [
        (grid[index], grid[index + 1])
        for index in range(steps) if values[index] * values[index + 1] < 0
    ]
    if not roots and not brackets:
        return Result(reason="no_convergence", start_date=start, end_date=end)
    if len(roots) + len(brackets) > 1:
        return Result(reason="multiple_solutions", start_date=start, end_date=end)

    if roots:
        root = roots[0]
    else:
        left, right = brackets[0]
        sign = present_value(left) > 0
        for _ in range(200):
            root = (left + right) / 2
            if right - left < 1e-13:
                break
            if (present_value(root) > 0) == sign:
                left = root
            else:
                right = root
    return Result(percent(Decimal(repr(math.expm1(root)))), start_date=start, end_date=end)
