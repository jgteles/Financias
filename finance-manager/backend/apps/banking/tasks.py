import logging
from decimal import Decimal, InvalidOperation

from celery import shared_task
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.accounts.models import BankAccount
from apps.investments.tasks import sync_connection_investments
from apps.transactions.models import BankTransaction

from .institutions import resolve_institution_name
from .models import BankingConnection
from .services import PluggyClient, PluggyPermanentError, PluggyTemporaryError

logger = logging.getLogger(__name__)


def decimal_value(value, default="0"):
    if value is None:
        return Decimal(default)
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return Decimal(default)


def date_value(value):
    if not value:
        return None
    parsed = parse_datetime(str(value))
    return parsed


@shared_task(bind=True, max_retries=5, default_retry_delay=60, rate_limit="60/m")
def sync_banking_connection(self, connection_id):
    # Uma conta desconectada não existe mais na Pluggy; um aviso atrasado não pode reativá-la.
    connection = BankingConnection.objects.filter(id=connection_id).exclude(
        status=BankingConnection.Status.DISCONNECTED
    ).first()
    if not connection:
        return

    connection.status = BankingConnection.Status.UPDATING
    connection.sync_attempt_count += 1
    connection.sync_error_code = ""
    connection.sync_error_message = ""
    connection.save(update_fields=["status", "sync_attempt_count", "sync_error_code", "sync_error_message", "updated_at"])

    client = PluggyClient()
    try:
        item = client.get_item(connection.item_id)
        raw_status = str(item.get("status", "UPDATING")).upper()

        status_mapping = {
            "PENDING": BankingConnection.Status.PENDING,
            "CONNECTED": BankingConnection.Status.CONNECTED,
            "UPDATING": BankingConnection.Status.UPDATING,
            "LOGIN_ERROR": BankingConnection.Status.LOGIN_ERROR,
            "OUTDATED": BankingConnection.Status.OUTDATED,
            "DISCONNECTED": BankingConnection.Status.DISCONNECTED,
        }
        connection.status = status_mapping.get(raw_status, BankingConnection.Status.CONNECTED)
        connection.consent_expires_at = date_value(item.get("consentExpiresAt"))
        connection.metadata = {
            key: item.get(key)
            for key in ("executionStatus", "statusDetail", "lastUpdatedAt", "nextAutoSyncAt")
            if item.get(key) is not None
        }

        accounts_payload = client.get_accounts(connection.item_id)
        connection.institution_name = resolve_institution_name(
            (item.get("connector") or {}).get("name", ""), accounts_payload, connection.institution_name,
        )
        latest_transaction_created_at = connection.last_transaction_created_at

        for account_payload in accounts_payload:
            pluggy_account_id = account_payload.get("id")
            if not pluggy_account_id:
                continue

            account, _ = BankAccount.objects.update_or_create(
                pluggy_id=pluggy_account_id,
                defaults={
                    "user": connection.user,
                    "connection": connection,
                    "type": account_payload.get("type") or "BANK",
                    "subtype": account_payload.get("subtype") or "",
                    "number": account_payload.get("number") or "",
                    "name": account_payload.get("name") or "",
                    "marketing_name": account_payload.get("marketingName") or "",
                    "balance": decimal_value(account_payload.get("balance")),
                    "currency_code": account_payload.get("currencyCode") or "BRL",
                    "owner": account_payload.get("owner") or "",
                    "tax_number": account_payload.get("taxNumber") or "",
                    "bank_data": account_payload.get("bankData") or {},
                    "credit_data": account_payload.get("creditData") or {},
                    "pluggy_created_at": date_value(account_payload.get("createdAt")),
                    "pluggy_updated_at": date_value(account_payload.get("updatedAt")),
                },
            )

            created_at_from = None
            if connection.initial_sync_completed:
                if connection.last_transaction_created_at:
                    created_at_from = connection.last_transaction_created_at.strftime("%Y-%m-%dT%H:%M:%S.000Z")

            next_query = None
            while True:
                page_payload = client.list_transactions(
                    account.pluggy_id,
                    created_at_from=created_at_from,
                    next_query=next_query,
                )
                with transaction.atomic():
                    for transaction_payload in page_payload.get("results", []):
                        pluggy_transaction_id = transaction_payload.get("id")
                        if not pluggy_transaction_id:
                            continue

                        pluggy_created_at = date_value(transaction_payload.get("createdAt"))
                        pluggy_updated_at = date_value(transaction_payload.get("updatedAt"))
                        if pluggy_created_at:
                            if latest_transaction_created_at is None or pluggy_created_at > latest_transaction_created_at:
                                latest_transaction_created_at = pluggy_created_at

                        BankTransaction.objects.update_or_create(
                            pluggy_id=pluggy_transaction_id,
                            defaults={
                                "user": connection.user,
                                "account": account,
                                "provider_id": transaction_payload.get("providerId") or "",
                                "provider_code": transaction_payload.get("providerCode") or "",
                                "description": transaction_payload.get("description") or "",
                                "description_raw": transaction_payload.get("descriptionRaw") or "",
                                "amount": decimal_value(transaction_payload.get("amount")),
                                "amount_in_account_currency": decimal_value(transaction_payload.get("amountInAccountCurrency")) if transaction_payload.get("amountInAccountCurrency") is not None else None,
                                "balance": decimal_value(transaction_payload.get("balance")) if transaction_payload.get("balance") is not None else None,
                                "currency_code": transaction_payload.get("currencyCode", "BRL"),
                                "date": date_value(transaction_payload.get("date")) or timezone.now(),
                                "category": transaction_payload.get("category") or "",
                                "category_id": transaction_payload.get("categoryId") or "",
                                "status": transaction_payload.get("status") or "POSTED",
                                "type": transaction_payload.get("type") or "DEBIT",
                                "operation_type": transaction_payload.get("operationType") or "",
                                "operation_type_additional_info": transaction_payload.get("operationTypeAdditionalInfo") or "",
                                "payment_data": transaction_payload.get("paymentData") or {},
                                "credit_card_metadata": transaction_payload.get("creditCardMetadata") or {},
                                "merchant": transaction_payload.get("merchant") or {},
                                "order": transaction_payload.get("order"),
                                "pluggy_created_at": pluggy_created_at,
                                "pluggy_updated_at": pluggy_updated_at,
                                "deleted_at": None,
                            },
                        )

                next_query = page_payload.get("next")
                if not next_query:
                    break

        connection.initial_sync_completed = True
        connection.last_sync_at = timezone.now()
        connection.last_transaction_sync_at = timezone.now()
        if latest_transaction_created_at:
            connection.last_transaction_created_at = latest_transaction_created_at
        connection.sync_attempt_count = 0
        connection.save(update_fields=["status", "institution_name", "consent_expires_at", "last_sync_at", "last_transaction_sync_at", "last_transaction_created_at", "initial_sync_completed", "sync_attempt_count", "metadata", "updated_at"])
        # Task própria: uma falha em investimentos não afeta a sincronização bancária.
        transaction.on_commit(lambda: sync_connection_investments.delay(connection.id))

    except PluggyTemporaryError as exc:
        connection.sync_error_code = exc.code_description or str(exc.status_code or "TEMPORARY")
        connection.sync_error_message = "Falha temporária na sincronização; nova tentativa automática será feita."
        connection.save(update_fields=["sync_error_code", "sync_error_message", "updated_at"])
        logger.warning("Pluggy sync temporary failure connection_id=%s request_id=%s code=%s", connection.id, exc.request_id, exc.code_description)
        retry_delay = 60
        if exc.status_code == 429:
            retry_delay = 120
        raise self.retry(exc=exc, countdown=retry_delay)

    except PluggyPermanentError as exc:
        connection.status = BankingConnection.Status.LOGIN_ERROR if exc.status_code in (401, 403) else connection.status
        connection.sync_error_code = exc.code_description or str(exc.status_code or "PERMANENT")
        connection.sync_error_message = "Sincronização recusada pela Pluggy; verifique a conexão ou consentimento."
        connection.save(update_fields=["status", "sync_error_code", "sync_error_message", "updated_at"])
        logger.error("Pluggy sync permanent failure connection_id=%s request_id=%s code=%s", connection.id, exc.request_id, exc.code_description)


def upsert_pluggy_transaction(account, payload):
    pluggy_transaction_id = payload.get("id")
    if not pluggy_transaction_id:
        return

    BankTransaction.objects.update_or_create(
        pluggy_id=pluggy_transaction_id,
        defaults={
            "user": account.user,
            "account": account,
            "provider_id": payload.get("providerId") or "",
            "provider_code": payload.get("providerCode") or "",
            "description": payload.get("description") or "",
            "description_raw": payload.get("descriptionRaw") or "",
            "amount": decimal_value(payload.get("amount")),
            "amount_in_account_currency": decimal_value(payload.get("amountInAccountCurrency")) if payload.get("amountInAccountCurrency") is not None else None,
            "balance": decimal_value(payload.get("balance")) if payload.get("balance") is not None else None,
            "currency_code": payload.get("currencyCode", "BRL"),
            "date": date_value(payload.get("date")) or timezone.now(),
            "category": payload.get("category") or "",
            "category_id": payload.get("categoryId") or "",
            "status": payload.get("status") or "POSTED",
            "type": payload.get("type") or "DEBIT",
            "operation_type": payload.get("operationType") or "",
            "operation_type_additional_info": payload.get("operationTypeAdditionalInfo") or "",
            "payment_data": payload.get("paymentData") or {},
            "credit_card_metadata": payload.get("creditCardMetadata") or {},
            "merchant": payload.get("merchant") or {},
            "order": payload.get("order"),
            "pluggy_created_at": date_value(payload.get("createdAt")),
            "pluggy_updated_at": date_value(payload.get("updatedAt")),
            "deleted_at": None,
        },
    )


@shared_task(bind=True, max_retries=5, default_retry_delay=60)
def sync_pluggy_transaction_ids(self, account_id, transaction_ids):
    account = BankAccount.objects.filter(pluggy_id=account_id).first()
    if not account:
        return

    client = PluggyClient()
    try:
        for start in range(0, len(transaction_ids), 500):
            payload = client.list_transactions(account_id, transaction_ids=transaction_ids[start:start + 500])
            with transaction.atomic():
                for transaction_payload in payload.get("results", []):
                    upsert_pluggy_transaction(account, transaction_payload)
    except PluggyTemporaryError as exc:
        raise self.retry(exc=exc, countdown=60)
    except PluggyPermanentError:
        logger.error("Pluggy transaction update permanently rejected account_id=%s", account_id)


@shared_task(bind=True, max_retries=5, default_retry_delay=60)
def sync_pluggy_created_transactions(self, account_id, created_link):
    account = BankAccount.objects.filter(pluggy_id=account_id).first()
    if not account:
        return

    client = PluggyClient()
    next_query = created_link
    try:
        while next_query:
            payload = client.list_transactions(account_id, next_query=next_query)
            with transaction.atomic():
                for transaction_payload in payload.get("results", []):
                    upsert_pluggy_transaction(account, transaction_payload)
            next_query = payload.get("next")
    except PluggyTemporaryError as exc:
        raise self.retry(exc=exc, countdown=60)
    except PluggyPermanentError:
        logger.error("Pluggy transaction creation permanently rejected account_id=%s", account_id)


@shared_task
def delete_pluggy_transactions(transaction_ids):
    if not transaction_ids:
        return
    BankTransaction.objects.filter(pluggy_id__in=transaction_ids).update(deleted_at=timezone.now())
