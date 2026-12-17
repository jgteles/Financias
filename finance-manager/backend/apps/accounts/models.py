from django.conf import settings
from django.db import models

from apps.banking.models import BankingConnection


class BankAccount(models.Model):
    class Type(models.TextChoices):
        BANK = "BANK", "Conta bancária"
        CREDIT = "CREDIT", "Cartão de crédito"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bank_accounts")
    connection = models.ForeignKey(BankingConnection, on_delete=models.CASCADE, related_name="accounts")
    pluggy_id = models.CharField(max_length=255, unique=True)
    type = models.CharField(max_length=16, choices=Type.choices)
    subtype = models.CharField(max_length=64, blank=True, default="")
    number = models.CharField(max_length=255, blank=True, default="")
    name = models.CharField(max_length=255, blank=True, default="")
    marketing_name = models.CharField(max_length=255, blank=True, default="")
    balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    currency_code = models.CharField(max_length=8, default="BRL")
    owner = models.CharField(max_length=255, blank=True, default="")
    tax_number = models.CharField(max_length=64, blank=True, default="")
    bank_data = models.JSONField(default=dict, blank=True)
    credit_data = models.JSONField(default=dict, blank=True)
    pluggy_created_at = models.DateTimeField(null=True, blank=True)
    pluggy_updated_at = models.DateTimeField(null=True, blank=True)
    last_synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name", "pluggy_id")

    def __str__(self):
        return self.name or self.pluggy_id
