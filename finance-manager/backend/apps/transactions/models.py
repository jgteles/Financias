from django.conf import settings
from django.db import models

from apps.accounts.models import BankAccount


class BankTransaction(models.Model):
    class MovementType(models.TextChoices):
        DEBIT = "DEBIT", "Despesa"
        CREDIT = "CREDIT", "Receita"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pendente"
        POSTED = "POSTED", "Efetuada"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bank_transactions")
    account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name="transactions")
    pluggy_id = models.CharField(max_length=255, unique=True)
    provider_id = models.CharField(max_length=255, blank=True, default="")
    provider_code = models.CharField(max_length=255, blank=True, default="")
    description = models.CharField(max_length=1024)
    description_raw = models.CharField(max_length=1024, blank=True, default="")
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    amount_in_account_currency = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    balance = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    currency_code = models.CharField(max_length=8, default="BRL")
    date = models.DateTimeField()
    category = models.CharField(max_length=255, blank=True, default="")
    category_id = models.CharField(max_length=64, blank=True, default="")
    # Categoria escolhida pelo usuário. A sincronização só grava `category`, então nunca a desfaz.
    custom_category = models.CharField(max_length=60, blank=True, default="", db_default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.POSTED)
    type = models.CharField(max_length=16, choices=MovementType.choices)
    operation_type = models.CharField(max_length=128, blank=True, default="")
    operation_type_additional_info = models.CharField(max_length=255, blank=True, default="")
    payment_data = models.JSONField(default=dict, blank=True)
    credit_card_metadata = models.JSONField(default=dict, blank=True)
    merchant = models.JSONField(default=dict, blank=True)
    order = models.PositiveIntegerField(null=True, blank=True)
    pluggy_created_at = models.DateTimeField(null=True, blank=True)
    pluggy_updated_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-date", "-order")
        indexes = [
            models.Index(fields=("user", "date"), name="tx_user_date_idx"),
            models.Index(fields=("account", "date"), name="tx_account_date_idx"),
        ]

    def __str__(self):
        return f"{self.description} ({self.amount})"
