from rest_framework import serializers

from .models import BankTransaction


class BankTransactionSerializer(serializers.ModelSerializer):
    is_internal_transfer = serializers.SerializerMethodField(
        help_text="As duas contas estão cadastradas: não conta como gasto nem como entrada."
    )

    def get_is_internal_transfer(self, transaction) -> bool:
        return transaction.id in self.context["internal_transfer_ids"]

    class Meta:
        model = BankTransaction
        fields = (
            "id", "pluggy_id", "account", "provider_id", "provider_code",
            "description", "description_raw", "amount", "amount_in_account_currency",
            "balance", "currency_code", "date", "category", "category_id", "custom_category",
            "is_internal_transfer", "status", "type", "operation_type", "operation_type_additional_info",
            "payment_data", "credit_card_metadata", "merchant", "order",
            "pluggy_created_at", "pluggy_updated_at", "deleted_at",
        )
        read_only_fields = fields


class TransactionCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = BankTransaction
        fields = ("custom_category",)
        extra_kwargs = {"custom_category": {"required": True}}
