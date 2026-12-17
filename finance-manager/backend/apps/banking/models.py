from django.conf import settings
from django.db import models


class BankingConnection(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Aguardando autorização"
        CONNECTED = "connected", "Conectada"
        UPDATING = "updating", "Sincronizando"
        LOGIN_ERROR = "login_error", "Falha de login"
        OUTDATED = "outdated", "Consentimento vencido"
        DISCONNECTED = "disconnected", "Desconectada"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="banking_connections")
    provider = models.CharField(max_length=32, default="pluggy")
    item_id = models.CharField(max_length=255, unique=True)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING)
    institution_name = models.CharField(max_length=255, blank=True, default="")
    consent_expires_at = models.DateTimeField(null=True, blank=True)
    last_sync_at = models.DateTimeField(null=True, blank=True)
    initial_sync_completed = models.BooleanField(default=False)
    last_transaction_sync_at = models.DateTimeField(null=True, blank=True)
    last_transaction_created_at = models.DateTimeField(null=True, blank=True)
    sync_error_code = models.CharField(max_length=64, blank=True, default="")
    sync_error_message = models.CharField(max_length=255, blank=True, default="")
    sync_attempt_count = models.PositiveIntegerField(default=0)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.institution_name or self.item_id} ({self.user.email})"


class PluggyWebhookEvent(models.Model):
    event_id = models.CharField(max_length=255, unique=True)
    event = models.CharField(max_length=128)
    item_id = models.CharField(max_length=255, blank=True, default="")
    account_id = models.CharField(max_length=255, blank=True, default="")
    payload = models.JSONField(default=dict, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.event} ({self.event_id})"
