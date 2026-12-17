import hashlib
import hmac

from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BankingConnection
from .serializers import (
    BankingConnectionSerializer,
    CompleteConnectionSerializer,
    ConnectTokenSerializer,
    PluggyWebhookSerializer,
)
from .services import PluggyClient, PluggyError
from .tasks import sync_banking_connection


class ConnectTokenView(APIView):
    @extend_schema(request=None, responses=ConnectTokenSerializer)
    def post(self, request):
        try:
            token = PluggyClient().create_connect_token(request.user.id)
        except PluggyError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({"connect_token": token})


class BankingConnectionListView(APIView):
    @extend_schema(responses=BankingConnectionSerializer(many=True))
    def get(self, request):
        connections = BankingConnection.objects.filter(user=request.user)
        return Response(BankingConnectionSerializer(connections, many=True).data)


class CompleteConnectionView(APIView):
    @extend_schema(request=CompleteConnectionSerializer, responses=BankingConnectionSerializer)
    def post(self, request):
        serializer = CompleteConnectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        connection, created = BankingConnection.objects.update_or_create(
            user=request.user,
            item_id=serializer.validated_data["item_id"],
            defaults={
                "institution_name": serializer.validated_data["institution_name"],
                "status": BankingConnection.Status.CONNECTED,
            },
        )
        sync_banking_connection.delay(connection.id)
        return Response(BankingConnectionSerializer(connection).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class BankingConnectionDetailView(APIView):
    def get_connection(self, request, connection_id):
        return BankingConnection.objects.filter(id=connection_id, user=request.user).first()

    @extend_schema(responses=BankingConnectionSerializer)
    def get(self, request, connection_id):
        connection = self.get_connection(request, connection_id)
        if not connection:
            return Response({"detail": "Conexão não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        return Response(BankingConnectionSerializer(connection).data)

    @extend_schema(responses={204: None})
    def delete(self, request, connection_id):
        connection = self.get_connection(request, connection_id)
        if not connection:
            return Response({"detail": "Conexão não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        try:
            PluggyClient().delete_item(connection.item_id)
        except PluggyError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        connection.status = BankingConnection.Status.DISCONNECTED
        connection.save(update_fields=["status", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class SyncConnectionView(APIView):
    @extend_schema(request=None, responses={202: BankingConnectionSerializer})
    def post(self, request, connection_id):
        connection = BankingConnection.objects.filter(id=connection_id, user=request.user).first()
        if not connection:
            return Response({"detail": "Conexão não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        connection.status = BankingConnection.Status.UPDATING
        connection.save(update_fields=["status", "updated_at"])
        sync_banking_connection.delay(connection.id)
        return Response(BankingConnectionSerializer(connection).data, status=status.HTTP_202_ACCEPTED)


class PluggyWebhookView(APIView):
    permission_classes = (permissions.AllowAny,)

    @extend_schema(request=PluggyWebhookSerializer, responses={202: None, 400: None, 401: None})
    def post(self, request):
        secret = settings.PLUGGY_WEBHOOK_SECRET
        if secret:
            signature = request.headers.get("X-Pluggy-Signature", "")
            digest = hmac.new(secret.encode(), request.body, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature, digest):
                return Response({"detail": "Assinatura inválida."}, status=status.HTTP_401_UNAUTHORIZED)

        item_id = request.data.get("itemId") or request.data.get("item_id")
        if not item_id:
            return Response({"detail": "itemId não informado."}, status=status.HTTP_400_BAD_REQUEST)

        connection = BankingConnection.objects.filter(item_id=str(item_id)).first()
        if not connection:
            return Response(status=status.HTTP_202_ACCEPTED)

        connection.updated_at = timezone.now()
        connection.save(update_fields=["updated_at"])
        sync_banking_connection.delay(connection.id)
        return Response(status=status.HTTP_202_ACCEPTED)
