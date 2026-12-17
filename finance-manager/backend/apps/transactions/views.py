from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BankTransaction
from .serializers import BankTransactionSerializer


class BankTransactionListView(APIView):
    @extend_schema(
        parameters=[OpenApiParameter(name="account", type=int, required=False)],
        responses=BankTransactionSerializer(many=True),
    )
    def get(self, request):
        transactions = BankTransaction.objects.filter(user=request.user, deleted_at__isnull=True).exclude(account__connection__status="disconnected").select_related("account")
        account_id = request.query_params.get("account")
        if account_id:
            transactions = transactions.filter(account_id=account_id)
        return Response(BankTransactionSerializer(transactions[:500], many=True).data)
