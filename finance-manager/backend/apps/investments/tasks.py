import logging

from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.banking.models import BankingConnection
from apps.banking.services import PluggyPermanentError, PluggyTemporaryError

from .models import InvestmentSyncState
from .services.portfolio import visible_investments
from .services.snapshots import capture_portfolio_snapshot
from .services.sync import sync_connection

logger = logging.getLogger(__name__)
Status = InvestmentSyncState.Status


def _set_state(connection, **values):
    InvestmentSyncState.objects.update_or_create(connection=connection, defaults=values)


@shared_task(bind=True, max_retries=5, rate_limit="60/m")
def sync_connection_investments(self, connection_id, full=False):
    connection = BankingConnection.objects.filter(id=connection_id).exclude(
        status=BankingConnection.Status.DISCONNECTED
    ).first()
    if not connection:
        return
    _set_state(connection, status=Status.SYNCING, last_attempt_at=timezone.now(), error_code="", error_message="")
    try:
        sync_connection(connection, full=full)
    except PluggyTemporaryError as exc:
        logger.warning(
            "Falha temporária em investimentos connection_id=%s request_id=%s status=%s",
            connection.id, exc.request_id, exc.status_code,
        )
        _set_state(
            connection, status=Status.ERROR, error_code=(exc.code_description or str(exc.status_code or "TEMPORARY"))[:64],
            error_message="Falha temporária na Pluggy; novas tentativas automáticas serão feitas.",
        )
        base = 120 if exc.status_code == 429 else 60
        raise self.retry(exc=exc, countdown=base * 2 ** self.request.retries)
    except PluggyPermanentError as exc:
        logger.error(
            "Falha permanente em investimentos connection_id=%s request_id=%s status=%s",
            connection.id, exc.request_id, exc.status_code,
        )
        _set_state(
            connection, status=Status.ERROR, error_code=(exc.code_description or str(exc.status_code or "PERMANENT"))[:64],
            error_message="A Pluggy recusou a consulta de investimentos; verifique a conexão ou o consentimento.",
        )
    except Exception:
        _set_state(connection, status=Status.ERROR, error_code="INTERNAL",
                   error_message="Erro inesperado ao sincronizar investimentos.")
        raise


@shared_task
def sync_all_investments():
    connections = BankingConnection.objects.exclude(status=BankingConnection.Status.DISCONNECTED)
    for connection_id in connections.values_list("id", flat=True):
        sync_connection_investments.delay(connection_id)


@shared_task
def capture_daily_snapshots(user_id=None):
    """Um usuário com erro não impede o snapshot dos demais."""
    users = get_user_model().objects.filter(is_active=True, investments__isnull=False).distinct()
    if user_id:
        users = users.filter(id=user_id)
    captured = 0
    for user in users.iterator():
        if not visible_investments(user).exists():
            continue
        try:
            captured += capture_portfolio_snapshot(user) is not None
        except Exception:
            logger.exception("Falha ao registrar snapshot user_id=%s", user.pk)
    return captured
