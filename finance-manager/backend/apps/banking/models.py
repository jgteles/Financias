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
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.institution_name or self.item_id} ({self.user.email})"
