from rest_framework import serializers

from .models import BankTransaction


class BankTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankTransaction
        fields = (
            "id", "pluggy_id", "account", "provider_id", "provider_code",
            "description", "description_raw", "amount", "amount_in_account_currency",
            "balance", "currency_code", "date", "category", "category_id",
            "status", "type", "operation_type", "operation_type_additional_info",
            "payment_data", "credit_card_metadata", "merchant", "order",
            "pluggy_created_at", "pluggy_updated_at", "deleted_at",
        )
        read_only_fields = fields
