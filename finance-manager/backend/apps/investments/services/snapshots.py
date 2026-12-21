"""Snapshots diários da carteira e de cada posição."""
import logging
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction

from ..models import InvestmentSnapshot, PortfolioSnapshot
from .portfolio import capital_position, income_breakdown, load_portfolio, portfolio_today, realized_profit

logger = logging.getLogger(__name__)


def capture_portfolio_snapshot(user):
    """Registra (ou atualiza) o snapshot de hoje. Dias anteriores nunca são alterados.

    Não aceita data: a Pluggy só informa a posição atual, então um dia perdido não pode ser
    recriado sem inventar saldo. Retorna None quando não há saldo disponível.
    """
    today = portfolio_today()
    with transaction.atomic():
        # Serializa execuções simultâneas (task diária e fim de sincronização) do mesmo usuário.
        get_user_model().objects.select_for_update().get(pk=user.pk)
        portfolio = load_portfolio(user, today=today)
        if portfolio.balance is None:
            logger.info("Snapshot ignorado user_id=%s motivo=%s", user.pk, portfolio.balance_reason)
            return None
        capital = capital_position(portfolio)
        has_history = any(item.transactions_synced_at for item in portfolio.investments)
        income = income_breakdown(portfolio)
        snapshot, _ = PortfolioSnapshot.objects.update_or_create(
            user=user, snapshot_date=today,
            defaults={
                "reference_date": portfolio.reference_date,
                "is_stale": "stale_balances" in portfolio.warnings,
                "total_balance": portfolio.balance,
                "invested_amount": capital["net_invested"],
                "realized_profit": realized_profit(portfolio),
                "unrealized_profit": capital["unrealized"],
                "income_received": income["total"] if has_history else None,
                "metadata": {
                    "warnings": sorted(portfolio.warnings),
                    "invested_amount_source": capital["source"],
                },
            },
        )
        snapshot.positions.all().delete()
        InvestmentSnapshot.objects.bulk_create([
            InvestmentSnapshot(
                portfolio_snapshot=snapshot, investment=item,
                balance=portfolio.value_of(item),
                quantity=item.quantity if item.is_reported else Decimal("0"),
                invested_amount=portfolio.books[item.id].cost if portfolio.books[item.id].complete else item.invested_amount,
                reference_date=item.reference_date if item.is_reported else None,
            )
            for item in portfolio.included
        ])
    return snapshot
