from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .internal_transfers import internal_transfer_ids
from .models import BankTransaction
from .serializers import BankTransactionSerializer, TransactionCategorySerializer

RECENT_LIMIT = 500


class PeriodSerializer(serializers.Serializer):
    start = serializers.DateTimeField(required=False)
    end = serializers.DateTimeField(required=False)


def visible_transactions(user):
    return (
        BankTransaction.objects.filter(user=user, deleted_at__isnull=True)
        .exclude(account__connection__status="disconnected")
        .select_related("account")
    )


def serialize_transactions(user, transactions, many=False):
    context = {"internal_transfer_ids": internal_transfer_ids(user, visible_transactions(user))}
    return BankTransactionSerializer(transactions, many=many, context=context).data


class BankTransactionListView(APIView):
    @extend_schema(
        parameters=[OpenApiParameter(name="account", type=int, required=False), PeriodSerializer],
        responses=BankTransactionSerializer(many=True),
        description=f"Com `start`, devolve o período inteiro. Sem ele, só as {RECENT_LIMIT} mais recentes.",
    )
    def get(self, request):
        period = PeriodSerializer(data=request.query_params)
        period.is_valid(raise_exception=True)
        start, end = period.validated_data.get("start"), period.validated_data.get("end")

        transactions = visible_transactions(request.user)
        account_id = request.query_params.get("account")
        if account_id:
            transactions = transactions.filter(account_id=account_id)
        if end:
            transactions = transactions.filter(date__lte=end)
        transactions = transactions.filter(date__gte=start) if start else transactions[:RECENT_LIMIT]
        return Response(serialize_transactions(request.user, transactions, many=True))


class BankTransactionDetailView(APIView):
    @extend_schema(
        request=TransactionCategorySerializer,
        responses=BankTransactionSerializer,
        description="Define a categoria escolhida pelo usuário. Vazio volta para a categoria do banco.",
    )
    def patch(self, request, transaction_id):
        transaction = get_object_or_404(visible_transactions(request.user), id=transaction_id)
        serializer = TransactionCategorySerializer(transaction, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serialize_transactions(request.user, transaction))
