from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BankAccount
from .serializers import BankAccountSerializer


class BankAccountListView(APIView):
    @extend_schema(responses=BankAccountSerializer(many=True))
    def get(self, request):
        accounts = BankAccount.objects.filter(user=request.user).exclude(connection__status="disconnected").select_related("connection")
        return Response(BankAccountSerializer(accounts, many=True).data)
