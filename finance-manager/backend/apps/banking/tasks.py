from celery import shared_task
from django.utils import timezone

from .models import BankingConnection
from .services import PluggyClient, PluggyError


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def sync_banking_connection(self, connection_id):
    connection = BankingConnection.objects.filter(id=connection_id).first()
    if not connection:
        return

    connection.status = BankingConnection.Status.UPDATING
    connection.save(update_fields=["status", "updated_at"])

    try:
        item = PluggyClient().get_item(connection.item_id)
        status = item.get("status", BankingConnection.Status.UPDATING)
        institution = item.get("connector", {}).get("name", connection.institution_name)

        allowed_statuses = {choice.value for choice in BankingConnection.Status}
        connection.status = status if status in allowed_statuses else BankingConnection.Status.CONNECTED
        connection.institution_name = institution or connection.institution_name
        connection.last_sync_at = timezone.now()
        connection.metadata = {
            key: item.get(key)
            for key in ("executionStatus", "statusDetail")
            if item.get(key) is not None
        }
        connection.save(update_fields=["status", "institution_name", "last_sync_at", "metadata", "updated_at"])
    except PluggyError:
        raise self.retry(exc=PluggyError("Falha temporária ao sincronizar conexão Pluggy."))
