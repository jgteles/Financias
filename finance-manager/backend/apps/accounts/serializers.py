from rest_framework import serializers

from .models import BankAccount


class BankAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankAccount
        fields = (
            "id", "pluggy_id", "connection", "type", "subtype", "number",
            "name", "marketing_name", "balance", "currency_code", "owner",
            "tax_number", "bank_data", "credit_data", "pluggy_updated_at",
            "last_synced_at",
        )
        read_only_fields = fields
