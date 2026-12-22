from rest_framework import serializers

from .models import Investment, InvestmentSyncState, InvestmentTransaction
from .services.portfolio import ASSET_CLASSES, METHODS, PERIODS


def money(**kwargs):
    return serializers.DecimalField(max_digits=20, decimal_places=2, **kwargs)


def percentage(**kwargs):
    return serializers.DecimalField(max_digits=20, decimal_places=4, allow_null=True, **kwargs)


class InvestmentSerializer(serializers.ModelSerializer):
    net_invested = money(allow_null=True, read_only=True)
    profit = money(allow_null=True, read_only=True)
    simple_return = percentage(read_only=True)
    is_stale = serializers.BooleanField(read_only=True)

    class Meta:
        model = Investment
        # raw_data fica fora: contém dados do titular.
        fields = (
            "id", "connection", "institution_name", "name", "code", "type", "subtype", "quantity", "unit_value",
            "invested_amount", "current_balance", "amount_profit", "currency_code", "status", "reference_date",
            "is_reported", "last_synced_at", "net_invested", "profit", "simple_return", "is_stale",
        )
        read_only_fields = fields


class InvestmentTransactionSerializer(serializers.ModelSerializer):
    transaction_type_display = serializers.CharField(source="get_transaction_type_display", read_only=True)

    class Meta:
        model = InvestmentTransaction
        fields = (
            "id", "transaction_type", "transaction_type_display", "direction", "description", "trade_date",
            "settlement_date", "quantity", "unit_value", "amount", "net_amount", "currency_code",
        )
        read_only_fields = fields


class SyncStateSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="connection.institution_name", read_only=True)

    class Meta:
        model = InvestmentSyncState
        fields = ("connection", "institution_name", "status", "last_attempt_at", "last_success_at", "error_code", "error_message")
        read_only_fields = fields


class PeriodQuerySerializer(serializers.Serializer):
    period = serializers.ChoiceField(choices=PERIODS, default="total")
    investment_id = serializers.IntegerField(required=False, min_value=1)
    asset_class = serializers.ChoiceField(
        choices=tuple(ASSET_CLASSES), required=False, help_text="Ignorado quando investment_id é informado",
    )


class ProfitabilityQuerySerializer(PeriodQuerySerializer):
    method = serializers.ChoiceField(choices=METHODS, required=False)


class InvestmentListQuerySerializer(serializers.Serializer):
    type = serializers.CharField(required=False)
    asset_class = serializers.ChoiceField(choices=tuple(ASSET_CLASSES), required=False)
    connection = serializers.IntegerField(required=False, min_value=1)


class SyncRequestSerializer(serializers.Serializer):
    full = serializers.BooleanField(default=False, help_text="Reimporta todo o histórico de movimentações")


class SyncResponseSerializer(serializers.Serializer):
    connections = serializers.IntegerField()


class IncomeMonthSerializer(serializers.Serializer):
    month = serializers.CharField(help_text="AAAA-MM")
    dividends = money()
    interest = money()
    coupons = money()
    other = money()
    amortizations = money()


class IncomeSerializer(serializers.Serializer):
    dividends = money()
    interest = money()
    coupons = money()
    other = money()
    amortizations = money(help_text="Devolução de principal; não compõe o total de rendimentos")
    received_in_cash = money()
    reinvested = money(help_text="Já incorporado ao saldo atual")
    total = money()
    pending = money()
    history = IncomeMonthSerializer(many=True)


class WarningSerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()


class DataQualitySerializer(serializers.Serializer):
    available = serializers.BooleanField()
    status = serializers.ChoiceField(choices=("ok", "partial", "stale", "unavailable"))
    is_stale = serializers.BooleanField()
    reason = serializers.CharField(allow_null=True)
    message = serializers.CharField(allow_null=True)
    warnings = WarningSerializer(many=True)


class MethodSerializer(serializers.Serializer):
    value = percentage(help_text="Pontos percentuais: 10 = 10%")
    available = serializers.BooleanField()
    reason = serializers.CharField(allow_null=True)
    message = serializers.CharField(allow_null=True)
    start_date = serializers.DateField(allow_null=True)
    end_date = serializers.DateField(allow_null=True)


class SimpleMethodSerializer(MethodSerializer):
    value_with_income = percentage(help_text="Inclui rendimentos pagos em dinheiro")


class SeriesPointSerializer(serializers.Serializer):
    date = serializers.DateField()
    value = percentage()


class TwrMethodSerializer(MethodSerializer):
    series = SeriesPointSerializer(many=True)


class MethodsSerializer(serializers.Serializer):
    simple = SimpleMethodSerializer(required=False)
    twr = TwrMethodSerializer(required=False)
    xirr = MethodSerializer(required=False, help_text="Taxa anualizada, base 365 dias")


class ProfitabilitySerializer(serializers.Serializer):
    period = serializers.ChoiceField(choices=PERIODS)
    investment_id = serializers.IntegerField(allow_null=True)
    asset_class = serializers.CharField(allow_null=True)
    currency_code = serializers.CharField()
    start_date = serializers.DateField(allow_null=True)
    end_date = serializers.DateField()
    reference_date = serializers.DateField(allow_null=True)
    current_balance = money(allow_null=True)
    opening_balance = money(allow_null=True)
    net_invested = money(allow_null=True)
    net_invested_source = serializers.CharField(allow_null=True)
    external_contributions = money()
    external_withdrawals = money()
    realized_profit = money(allow_null=True)
    unrealized_profit = money(allow_null=True, help_text="Da posição atual, desde a compra")
    valuation_gain = money(allow_null=True)
    total_profit = money(allow_null=True)
    income = IncomeSerializer()
    methods = MethodsSerializer()
    data_quality = DataQualitySerializer()


class AllocationSerializer(serializers.Serializer):
    type = serializers.CharField()
    balance = money()
    percentage = serializers.DecimalField(max_digits=6, decimal_places=2)


class SummarySerializer(serializers.Serializer):
    currency_code = serializers.CharField()
    current_balance = money(allow_null=True)
    net_invested = money(allow_null=True)
    net_invested_source = serializers.CharField(allow_null=True)
    realized_profit = money(allow_null=True)
    unrealized_profit = money(allow_null=True)
    simple_return = percentage()
    income = IncomeSerializer()
    allocation = AllocationSerializer(many=True)
    investments_count = serializers.IntegerField()
    reference_date = serializers.DateField(allow_null=True)
    last_synced_at = serializers.DateTimeField(allow_null=True)
    data_quality = DataQualitySerializer()
    sync = SyncStateSerializer(many=True)


class SnapshotSerializer(serializers.Serializer):
    snapshot_date = serializers.DateField()
    reference_date = serializers.DateField(allow_null=True)
    is_stale = serializers.BooleanField(allow_null=True)
    total_balance = money()
    invested_amount = money(allow_null=True)
    realized_profit = money(allow_null=True)
    unrealized_profit = money(allow_null=True)
    income_received = money(allow_null=True)
    simple_return = percentage()


class B3ImportRequestSerializer(serializers.Serializer):
    MAX_FILE_SIZE = 4 * 1024 * 1024  # A Vercel recusa requisições acima de 4,5 MB.

    file = serializers.FileField(help_text="Extrato de Negociação ou de Movimentação da B3 (.xlsx)")
    connection = serializers.IntegerField(min_value=1)
    institutions = serializers.ListField(
        child=serializers.CharField(), default=list, help_text="Corretoras do extrato a importar; vazio importa todas",
    )
    confirm = serializers.BooleanField(default=False, help_text="Sem confirmação, nada é gravado")

    def validate_file(self, value):
        if value.size > self.MAX_FILE_SIZE:
            raise serializers.ValidationError("O arquivo deve ter no máximo 4 MB. Exporte um período menor.")
        return value


def quantity(**kwargs):
    return serializers.DecimalField(max_digits=28, decimal_places=10, **kwargs)


class B3ImportAssetSerializer(serializers.Serializer):
    code = serializers.CharField()
    name = serializers.CharField()
    imported = serializers.IntegerField()
    covered = serializers.IntegerField(help_text="Linhas que a Pluggy já informa")
    repeated = serializers.IntegerField(help_text="Linhas importadas antes")
    kept_original = serializers.BooleanField(help_text="Descartado por tornar inconsistente um histórico completo")
    position = quantity(allow_null=True)
    explained_quantity = quantity()
    was_complete = serializers.BooleanField()
    complete = serializers.BooleanField()
    net_invested = money(allow_null=True)


class B3ImportDivergenceSerializer(serializers.Serializer):
    code = serializers.CharField()
    date = serializers.DateField()
    type = serializers.CharField()
    b3_quantity = quantity()
    pluggy_quantity = quantity()


class B3ImportIgnoredSerializer(serializers.Serializer):
    label = serializers.CharField()
    count = serializers.IntegerField()


class B3ImportResultSerializer(serializers.Serializer):
    confirmed = serializers.BooleanField()
    kind = serializers.ChoiceField(choices=("trades", "movements"))
    imported = serializers.IntegerField()
    start_date = serializers.DateField(allow_null=True)
    end_date = serializers.DateField(allow_null=True)
    institutions = serializers.ListField(child=serializers.CharField())
    assets = B3ImportAssetSerializer(many=True)
    divergences = B3ImportDivergenceSerializer(many=True)
    unmatched = serializers.ListField(child=serializers.CharField())
    ignored = B3ImportIgnoredSerializer(many=True)
