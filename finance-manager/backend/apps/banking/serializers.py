from rest_framework import serializers

from .models import BankingConnection


class BankingConnectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankingConnection
        fields = (
            "id", "provider", "item_id", "status", "institution_name",
            "consent_expires_at", "last_sync_at", "created_at", "updated_at",
        )
        read_only_fields = fields


class CompleteConnectionSerializer(serializers.Serializer):
    item_id = serializers.CharField(max_length=255)
    institution_name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class ConnectTokenSerializer(serializers.Serializer):
    connect_token = serializers.CharField()


class PluggyWebhookSerializer(serializers.Serializer):
    itemId = serializers.CharField(required=False)
    item_id = serializers.CharField(required=False)
