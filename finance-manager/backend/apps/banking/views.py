import hashlib
import hmac
import time

from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BankingConnection, PluggyWebhookEvent
from .serializers import (
    BankingConnectionSerializer,
    CompleteConnectionSerializer,
    ConnectTokenSerializer,
    PluggyWebhookSerializer,
)
from .services import PluggyClient, PluggyError
from .tasks import (
    delete_pluggy_transactions,
    sync_banking_connection,
    sync_pluggy_created_transactions,
    sync_pluggy_transaction_ids,
)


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
        """Remove a conta e apaga os dados importados por ela. Para só encerrar o acesso, use ``disconnect/``."""
        connection = self.get_connection(request, connection_id)
        if not connection:
            return Response({"detail": "Conexão não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        if connection.status != BankingConnection.Status.DISCONNECTED:
            try:
                PluggyClient().delete_item(connection.item_id)
            except PluggyError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        connection.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DisconnectConnectionView(APIView):
    @extend_schema(request=None, responses=BankingConnectionSerializer)
    def post(self, request, connection_id):
        """Encerra o acesso na Pluggy. A conta continua na lista e os dados importados são mantidos."""
        connection = BankingConnection.objects.filter(id=connection_id, user=request.user).first()
        if not connection:
            return Response({"detail": "Conexão não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        if connection.status != BankingConnection.Status.DISCONNECTED:
            try:
                PluggyClient().delete_item(connection.item_id)
            except PluggyError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
            connection.status = BankingConnection.Status.DISCONNECTED
            connection.save(update_fields=["status", "updated_at"])
        return Response(BankingConnectionSerializer(connection).data)


class SyncConnectionView(APIView):
    @extend_schema(request=None, responses={202: BankingConnectionSerializer})
    def post(self, request, connection_id):
        connection = BankingConnection.objects.filter(id=connection_id, user=request.user).first()
        if not connection:
            return Response({"detail": "Conexão não encontrada."}, status=status.HTTP_404_NOT_FOUND)
        if connection.status == BankingConnection.Status.DISCONNECTED:
            return Response(
                {"detail": "Esta conta está desconectada. Conecte-a novamente para sincronizar."},
                status=status.HTTP_409_CONFLICT,
            )
        connection.status = BankingConnection.Status.UPDATING
        connection.save(update_fields=["status", "updated_at"])
        sync_banking_connection.delay(connection.id)
        return Response(BankingConnectionSerializer(connection).data, status=status.HTTP_202_ACCEPTED)


class PluggyWebhookView(APIView):
    permission_classes = (permissions.AllowAny,)

    @extend_schema(request=PluggyWebhookSerializer, responses={202: None, 400: None, 401: None})
    def post(self, request):
        secret = settings.PLUGGY_WEBHOOK_SECRET
        if not secret and settings.PLUGGY_WEBHOOK_REQUIRE_SIGNATURE:
            return Response({"detail": "Webhook sem assinatura configurada."}, status=status.HTTP_401_UNAUTHORIZED)
        if secret:
            signature_header = request.headers.get("X-Pluggy-Signature", "")
            parts = dict(part.strip().split("=", 1) for part in signature_header.split(",") if "=" in part)
            timestamp = parts.get("t")
            signature = parts.get("v1")
            try:
                timestamp_number = int(timestamp)
            except (TypeError, ValueError):
                return Response({"detail": "Assinatura inválida."}, status=status.HTTP_401_UNAUTHORIZED)
            if abs(time.time() - timestamp_number) > 300:
                return Response({"detail": "Assinatura expirada."}, status=status.HTTP_401_UNAUTHORIZED)
            expected = hmac.new(secret.encode(), f"{timestamp}.{request.body.decode()}".encode(), hashlib.sha256).hexdigest()
            if not signature or not hmac.compare_digest(signature, expected):
                return Response({"detail": "Assinatura inválida."}, status=status.HTTP_401_UNAUTHORIZED)

        client_id = request.data.get("clientId")
        if client_id and settings.PLUGGY_CLIENT_ID and client_id != settings.PLUGGY_CLIENT_ID:
            return Response({"detail": "Aplicação Pluggy inválida."}, status=status.HTTP_401_UNAUTHORIZED)

        event_id = request.data.get("eventId")
        event = request.data.get("event", "")
        item_id = request.data.get("itemId") or request.data.get("item_id")
        if event_id:
            webhook_event, created = PluggyWebhookEvent.objects.get_or_create(
                event_id=str(event_id),
                defaults={
                    "event": event,
                    "item_id": str(item_id or ""),
                    "account_id": str(request.data.get("accountId") or ""),
                    "payload": request.data,
                },
            )
            if not created:
                return Response(status=status.HTTP_202_ACCEPTED)

        if not item_id:
            return Response(status=status.HTTP_202_ACCEPTED)

        connection = BankingConnection.objects.filter(item_id=str(item_id)).first()
        if not connection:
            return Response(status=status.HTTP_202_ACCEPTED)

        connection.updated_at = timezone.now()
        connection.save(update_fields=["updated_at"])

        if event in ("item/created", "item/updated"):
            sync_banking_connection.delay(connection.id)
        elif event == "item/error":
            error = request.data.get("error") or {}
            connection.status = BankingConnection.Status.LOGIN_ERROR
            connection.sync_error_code = str(error.get("code") or "ITEM_ERROR")
            connection.sync_error_message = "A Pluggy informou um erro na conexão bancária."
            connection.save(update_fields=["status", "sync_error_code", "sync_error_message", "updated_at"])
        elif event == "item/deleted":
            connection.status = BankingConnection.Status.DISCONNECTED
            connection.save(update_fields=["status", "updated_at"])

        account_id = request.data.get("accountId")
        if event == "transactions/updated":
            transaction_ids = request.data.get("transactionIds") or []
            sync_pluggy_transaction_ids.delay(str(account_id), transaction_ids)
        elif event == "transactions/deleted":
            delete_pluggy_transactions.delay(request.data.get("transactionIds") or [])
        elif event == "transactions/created":
            created_link = request.data.get("createdTransactionsLinkV2") or request.data.get("createdTransactionsLink")
            if account_id and created_link:
                sync_pluggy_created_transactions.delay(str(account_id), created_link)

        if event_id:
            PluggyWebhookEvent.objects.filter(event_id=str(event_id)).update(processed_at=timezone.now())
        return Response(status=status.HTTP_202_ACCEPTED)
