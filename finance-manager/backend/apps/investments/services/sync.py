"""Importação de posições e movimentações de investimento pela Pluggy (API v2, cursor)."""
import logging
from datetime import date, timedelta, timezone as datetime_timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from apps.banking.models import BankingConnection
from apps.banking.services import PluggyClient, PluggyPermanentError

from ..models import Investment, InvestmentSyncState, InvestmentTransaction
from .b3_import import drop_superseded
from .cash_flows import rebuild_connection_cash_flows
from .classification import classify_transaction, resolve_direction
from .snapshots import capture_portfolio_snapshot

logger = logging.getLogger(__name__)

# Datas de mercado brasileiras são publicadas no horário de Brasília.
MARKET_TIME_ZONE = ZoneInfo("America/Sao_Paulo")
# Reconsulta com folga: instituições publicam movimentações com atraso.
INCREMENTAL_OVERLAP = timedelta(days=7)


def optional_decimal(value, places):
    """Converte sem inventar: ausente ou inválido vira None, nunca zero."""
    if value is None or value == "":
        return None
    try:
        number = Decimal(str(value))
        return number.quantize(places) if number.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def money(value):
    return optional_decimal(value, Decimal("0.01"))


def units(value):
    return optional_decimal(value, Decimal("0.0000000001"))


def market_date(value) -> date | None:
    """Data civil do evento. Meia-noite UTC é como a Pluggy representa datas sem hora."""
    if not value:
        return None
    text = str(value)
    try:
        moment = parse_datetime(text)
        if moment is None or len(text) <= 10:
            return parse_date(text[:10])
    except ValueError:
        return None
    if timezone.is_naive(moment):
        return moment.date()
    utc = moment.astimezone(datetime_timezone.utc)
    if (utc.hour, utc.minute, utc.second) == (0, 0, 0):
        return utc.date()
    return moment.astimezone(MARKET_TIME_ZONE).date()


def text(value, limit):
    return str(value or "")[:limit]


def fetch_all(fetch_page):
    """Percorre as páginas por cursor até ``next`` ser nulo."""
    results, next_query, seen = [], None, set()
    while True:
        page = fetch_page(next_query)
        results.extend(page.get("results") or [])
        next_query = page.get("next")
        if not next_query or next_query in seen:
            return results
        seen.add(next_query)


def upsert_investment(connection, payload, now):
    investment, _ = Investment.objects.update_or_create(
        connection=connection, external_id=payload["id"],
        defaults={
            "user_id": connection.user_id,
            "name": text(payload.get("name"), 255),
            "code": text(payload.get("code"), 64),
            "type": text(payload.get("type"), 32),
            "subtype": text(payload.get("subtype"), 32),
            "institution_name": text((payload.get("institution") or {}).get("name") or connection.institution_name, 255),
            "quantity": units(payload.get("quantity")),
            "unit_value": units(payload.get("value")),
            "invested_amount": money(payload.get("amountOriginal")),
            "current_balance": money(payload.get("balance")),
            "amount_profit": money(payload.get("amountProfit")),
            "currency_code": text(payload.get("currencyCode") or "BRL", 8),
            "status": text(payload.get("status"), 32),
            "reference_date": market_date(payload.get("date")),
            "is_reported": True,
            "last_synced_at": now,
            "raw_data": payload,
        },
    )
    return investment


def upsert_transaction(investment, payload):
    """Retorna False quando faltam os campos obrigatórios (id e data)."""
    trade_date = market_date(payload.get("date"))
    if not payload.get("id") or trade_date is None:
        return False
    raw_type = payload.get("type")
    InvestmentTransaction.objects.update_or_create(
        investment=investment, external_id=payload["id"],
        defaults={
            "transaction_type": classify_transaction(
                raw_type, payload.get("description"), units(payload.get("quantity")),
            ),
            "direction": resolve_direction(raw_type, payload.get("movementType")),
            "description": text(payload.get("description"), 1024),
            "trade_date": trade_date,
            "settlement_date": market_date(payload.get("tradeDate")),
            "quantity": units(payload.get("quantity")),
            "unit_value": units(payload.get("value")),
            "amount": money(payload.get("amount")),
            "net_amount": money(payload.get("netAmount")),
            # A movimentação da Pluggy não traz moeda: vale a do investimento.
            "currency_code": investment.currency_code,
            "raw_data": payload,
        },
    )
    return True


def sync_connection(connection, full=False):
    """Sincroniza uma conexão. A rede é consultada antes; a gravação é uma única transação.

    Erros temporários da Pluggy sobem para a task (retry) sem deixar dados pela metade.
    """
    client = PluggyClient()
    started_at = timezone.now()
    item = client.get_item(connection.item_id)
    product = (item.get("statusDetail") or {}).get("investments") or {}
    positions = [
        payload for payload in fetch_all(lambda cursor: client.list_investments(connection.item_id, next_query=cursor))
        if payload.get("id")
    ]

    watermarks = dict(connection.investments.values_list("external_id", "transactions_synced_at"))
    movements, failed = {}, 0
    for payload in positions:
        external_id = payload["id"]
        since = None if full else watermarks.get(external_id)
        created_from = (since - INCREMENTAL_OVERLAP).strftime("%Y-%m-%dT%H:%M:%S.000Z") if since else None
        try:
            movements[external_id] = fetch_all(lambda cursor: client.list_investment_transactions(
                external_id, created_at_from=created_from, next_query=cursor,
            ))
        except PluggyPermanentError as exc:
            if exc.status_code in (401, 503):
                raise
            # A posição ainda é útil; o histórico incompleto é detectado nos cálculos.
            failed += 1
            logger.warning("Movimentações recusadas connection_id=%s status=%s", connection.id, exc.status_code)

    skipped = 0
    with transaction.atomic():
        connection = BankingConnection.objects.select_for_update().get(pk=connection.pk)
        for payload in positions:
            investment = upsert_investment(connection, payload, started_at)
            if payload["id"] in movements:
                for entry in movements[payload["id"]]:
                    skipped += not upsert_transaction(investment, entry)
                investment.transactions_synced_at = started_at
                investment.save(update_fields=["transactions_synced_at", "updated_at"])
        # Só conclui que uma posição sumiu se a coleta de investimentos deu certo. Nada é apagado.
        if product.get("isUpdated") is not False:
            connection.investments.exclude(
                external_id__in=[payload["id"] for payload in positions]
            ).update(is_reported=False)
        drop_superseded(connection)
        rebuild_connection_cash_flows(connection)

        partial = bool(failed or skipped or product.get("isUpdated") is False)
        InvestmentSyncState.objects.update_or_create(connection=connection, defaults={
            "status": InvestmentSyncState.Status.PARTIAL if partial else InvestmentSyncState.Status.SUCCESS,
            "last_success_at": timezone.now(),
            "error_code": "PARTIAL" if partial else "",
            "error_message": "Parte dos dados não foi fornecida pela instituição." if partial else "",
        })
    if connection.status != BankingConnection.Status.DISCONNECTED:
        capture_portfolio_snapshot(connection.user)
    return len(positions)
