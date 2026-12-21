from django.conf import settings
from django.db import models

from apps.banking.models import BankingConnection

MONEY = {"max_digits": 20, "decimal_places": 2}
# Cotas de fundos e preços unitários chegam com mais casas do que valores monetários.
UNITS = {"max_digits": 28, "decimal_places": 10}


class InvestmentSyncState(models.Model):
    """Estado da sincronização de investimentos, separado do estado bancário da conexão."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        SYNCING = "syncing", "Sincronizando"
        SUCCESS = "success", "Concluída"
        PARTIAL = "partial", "Concluída com ressalvas"
        ERROR = "error", "Falha"

    connection = models.OneToOneField(BankingConnection, on_delete=models.CASCADE, related_name="investment_sync")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    last_success_at = models.DateTimeField(null=True, blank=True)
    error_code = models.CharField(max_length=64, blank=True, default="")
    error_message = models.CharField(max_length=255, blank=True, default="")


class Investment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="investments")
    connection = models.ForeignKey(BankingConnection, on_delete=models.CASCADE, related_name="investments")
    external_id = models.CharField(max_length=255)
    name = models.CharField(max_length=255, blank=True, default="")
    code = models.CharField(max_length=64, blank=True, default="")
    type = models.CharField(max_length=32, blank=True, default="")
    subtype = models.CharField(max_length=32, blank=True, default="")
    institution_name = models.CharField(max_length=255, blank=True, default="")
    # Campos nulos significam "não informado pela instituição", nunca zero.
    quantity = models.DecimalField(**UNITS, null=True, blank=True)
    unit_value = models.DecimalField(**UNITS, null=True, blank=True)
    invested_amount = models.DecimalField(**MONEY, null=True, blank=True, help_text="amountOriginal da Pluggy")
    current_balance = models.DecimalField(**MONEY, null=True, blank=True, help_text="balance (valor líquido) da Pluggy")
    amount_profit = models.DecimalField(**MONEY, null=True, blank=True, help_text="amountProfit da Pluggy")
    currency_code = models.CharField(max_length=8, default="BRL")
    status = models.CharField(max_length=32, blank=True, default="")
    reference_date = models.DateField(null=True, blank=True, help_text="Data real do saldo (campo date da Pluggy)")
    is_reported = models.BooleanField(default=True, help_text="Falso quando a Pluggy deixou de listar a posição")
    last_synced_at = models.DateTimeField(null=True, blank=True)
    transactions_synced_at = models.DateTimeField(null=True, blank=True)
    raw_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name", "id")
        constraints = [
            models.UniqueConstraint(fields=("connection", "external_id"), name="uniq_investment_connection_external"),
        ]
        indexes = [models.Index(fields=("user", "type"), name="inv_user_type_idx")]

    def __str__(self):
        return self.name or self.external_id


class InvestmentTransaction(models.Model):
    class Type(models.TextChoices):
        EXTERNAL_CONTRIBUTION = "external_contribution", "Aporte externo"
        EXTERNAL_WITHDRAWAL = "external_withdrawal", "Retirada externa"
        BUY = "buy", "Compra"
        SELL = "sell", "Venda"
        DIVIDEND = "dividend", "Dividendo"
        INTEREST = "interest", "Juros"
        COUPON = "coupon", "Cupom"
        AMORTIZATION = "amortization", "Amortização"
        OTHER_INCOME = "other_income", "Outros rendimentos"
        FEE = "fee", "Taxa"
        TAX = "tax", "Imposto"
        INTERNAL_TRANSFER = "internal_transfer", "Transferência interna"
        OTHER = "other", "Outros"

    class Direction(models.TextChoices):
        CREDIT = "CREDIT", "Entrada na posição"
        DEBIT = "DEBIT", "Saída da posição"

    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name="transactions")
    external_id = models.CharField(max_length=255)
    transaction_type = models.CharField(max_length=32, choices=Type.choices, default=Type.OTHER)
    direction = models.CharField(max_length=8, choices=Direction.choices, blank=True, default="")
    description = models.CharField(max_length=1024, blank=True, default="")
    trade_date = models.DateField(help_text="Campo date da Pluggy: quando a operação foi feita")
    settlement_date = models.DateField(null=True, blank=True, help_text="Campo tradeDate da Pluggy: quando foi confirmada")
    quantity = models.DecimalField(**UNITS, null=True, blank=True)
    unit_value = models.DecimalField(**UNITS, null=True, blank=True)
    amount = models.DecimalField(**MONEY, null=True, blank=True, help_text="Valor bruto")
    net_amount = models.DecimalField(**MONEY, null=True, blank=True, help_text="Valor após despesas e impostos")
    currency_code = models.CharField(max_length=8, default="BRL")
    raw_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-trade_date", "-id")
        constraints = [
            models.UniqueConstraint(fields=("investment", "external_id"), name="uniq_investment_transaction_external"),
        ]
        indexes = [models.Index(fields=("investment", "trade_date"), name="invtx_investment_date_idx")]

    def __str__(self):
        return f"{self.get_transaction_type_display()} {self.trade_date}"


class PortfolioCashFlow(models.Model):
    """Parcela de cada movimentação que cruzou a fronteira da carteira (derivada, reconstruível)."""

    class FlowType(models.TextChoices):
        CONTRIBUTION = "contribution", "Aporte"
        WITHDRAWAL = "withdrawal", "Retirada"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="portfolio_cash_flows")
    investment = models.ForeignKey(Investment, null=True, blank=True, on_delete=models.CASCADE, related_name="cash_flows")
    flow_type = models.CharField(max_length=16, choices=FlowType.choices)
    amount = models.DecimalField(**MONEY)
    occurred_at = models.DateField()
    source_transaction = models.OneToOneField(InvestmentTransaction, on_delete=models.CASCADE, related_name="cash_flow")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("occurred_at", "id")
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name="cash_flow_amount_positive")]
        indexes = [models.Index(fields=("user", "occurred_at"), name="flow_user_date_idx")]


class PortfolioSnapshot(models.Model):
    """Fotografia diária. Há uma carteira por usuário, na moeda base do sistema."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="portfolio_snapshots")
    snapshot_date = models.DateField()
    reference_date = models.DateField(null=True, blank=True, help_text="Data do saldo mais antigo que compõe o total")
    is_stale = models.BooleanField(default=False)
    total_balance = models.DecimalField(**MONEY)
    invested_amount = models.DecimalField(**MONEY, null=True, blank=True)
    realized_profit = models.DecimalField(**MONEY, null=True, blank=True)
    unrealized_profit = models.DecimalField(**MONEY, null=True, blank=True)
    income_received = models.DecimalField(**MONEY, null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("snapshot_date",)
        constraints = [models.UniqueConstraint(fields=("user", "snapshot_date"), name="uniq_portfolio_snapshot_day")]


class InvestmentSnapshot(models.Model):
    portfolio_snapshot = models.ForeignKey(PortfolioSnapshot, on_delete=models.CASCADE, related_name="positions")
    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name="snapshots")
    balance = models.DecimalField(**MONEY)
    quantity = models.DecimalField(**UNITS, null=True, blank=True)
    invested_amount = models.DecimalField(**MONEY, null=True, blank=True)
    reference_date = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("portfolio_snapshot", "investment"), name="uniq_investment_snapshot_day"),
        ]
