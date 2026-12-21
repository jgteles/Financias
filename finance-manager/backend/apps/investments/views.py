from collections import defaultdict

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.banking.models import BankingConnection

from .models import InvestmentSnapshot, InvestmentSyncState, PortfolioSnapshot
from .serializers import (
    B3ImportRequestSerializer, B3ImportResultSerializer,
    InvestmentListQuerySerializer, InvestmentSerializer, InvestmentTransactionSerializer, PeriodQuerySerializer,
    ProfitabilityQuerySerializer, ProfitabilitySerializer, SnapshotSerializer, SummarySerializer,
    SyncRequestSerializer, SyncResponseSerializer,
)
from .services.b3_import import import_statement
from .services.b3_statement import StatementError, read_statement
from .services.portfolio import (
    ASSET_CLASSES, BASE_CURRENCY, METHODS, build_profitability, build_summary, investment_metrics, load_portfolio, period_start, portfolio_today,
    visible_investments,
)
from .services.profitability import simple_return
from .tasks import sync_connection_investments


def validated_query(serializer_class, request):
    serializer = serializer_class(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def owned_investment(request, investment_id):
    """404 também para investimentos de outros usuários, sem revelar que existem."""
    return get_object_or_404(visible_investments(request.user), id=investment_id)


def serialize_investment(investment, portfolio):
    for name, value in investment_metrics(portfolio, investment).items():
        setattr(investment, name, value)
    return InvestmentSerializer(investment).data


class InvestmentListView(APIView):
    @extend_schema(parameters=[InvestmentListQuerySerializer], responses=InvestmentSerializer(many=True))
    def get(self, request):
        filters = validated_query(InvestmentListQuerySerializer, request)
        investments = visible_investments(request.user).defer("raw_data")
        if "type" in filters:
            investments = investments.filter(type=filters["type"])
        if "connection" in filters:
            investments = investments.filter(connection_id=filters["connection"])
        if "asset_class" in filters:
            investments = investments.filter(type__in=ASSET_CLASSES[filters["asset_class"]])
        portfolio = load_portfolio(request.user)
        return Response([serialize_investment(item, portfolio) for item in investments])


class InvestmentDetailView(APIView):
    @extend_schema(responses=InvestmentSerializer)
    def get(self, request, investment_id):
        investment = owned_investment(request, investment_id)
        return Response(serialize_investment(investment, load_portfolio(request.user, investment)))


class InvestmentTransactionListView(APIView):
    @extend_schema(responses=InvestmentTransactionSerializer(many=True))
    def get(self, request, investment_id):
        transactions = owned_investment(request, investment_id).transactions.defer("raw_data")
        return Response(InvestmentTransactionSerializer(transactions, many=True).data)


class InvestmentSummaryView(APIView):
    @extend_schema(responses=SummarySerializer)
    def get(self, request):
        summary = build_summary(request.user)
        summary["sync"] = InvestmentSyncState.objects.filter(connection__user=request.user).exclude(
            connection__status=BankingConnection.Status.DISCONNECTED
        ).select_related("connection")
        return Response(SummarySerializer(summary).data)


class ProfitabilityView(APIView):
    @extend_schema(parameters=[ProfitabilityQuerySerializer], responses=ProfitabilitySerializer)
    def get(self, request):
        query = validated_query(ProfitabilityQuerySerializer, request)
        investment = owned_investment(request, query["investment_id"]) if "investment_id" in query else None
        methods = (query["method"],) if "method" in query else METHODS
        return Response(ProfitabilitySerializer(
            build_profitability(request.user, query["period"], methods, investment, query.get("asset_class"))
        ).data)


def class_snapshots(user, asset_class, start):
    """Soma, por dia, as posições da classe já registradas nos snapshots individuais."""
    positions = InvestmentSnapshot.objects.filter(
        portfolio_snapshot__user=user, investment__currency_code=BASE_CURRENCY,
        investment__in=visible_investments(user).filter(type__in=ASSET_CLASSES[asset_class]),
        **({"portfolio_snapshot__snapshot_date__gte": start} if start else {}),
    ).select_related("portfolio_snapshot").order_by("portfolio_snapshot__snapshot_date")
    days = defaultdict(list)
    for item in positions:
        days[item.portfolio_snapshot.snapshot_date].append(item)
    rows = []
    for day, items in days.items():
        balance = sum(item.balance for item in items)
        invested = [item.invested_amount for item in items]
        references = [item.reference_date for item in items if item.balance]
        total_invested = None if None in invested else sum(invested)
        rows.append({
            "snapshot_date": day, "reference_date": min(references) if references and all(references) else None,
            "is_stale": None, "total_balance": balance, "invested_amount": total_invested,
            "realized_profit": None, "unrealized_profit": None, "income_received": None,
            "simple_return": simple_return(balance, total_invested).value,
        })
    return rows


class SnapshotListView(APIView):
    @extend_schema(parameters=[PeriodQuerySerializer], responses=SnapshotSerializer(many=True))
    def get(self, request):
        query = validated_query(PeriodQuerySerializer, request)
        start = period_start(query["period"], portfolio_today())
        if "investment_id" in query:
            investment = owned_investment(request, query["investment_id"])
            positions = InvestmentSnapshot.objects.filter(
                investment=investment, portfolio_snapshot__user=request.user,
            ).select_related("portfolio_snapshot").order_by("portfolio_snapshot__snapshot_date")
            if start:
                positions = positions.filter(portfolio_snapshot__snapshot_date__gte=start)
            rows = [{
                "snapshot_date": item.portfolio_snapshot.snapshot_date, "reference_date": item.reference_date,
                "is_stale": None, "total_balance": item.balance, "invested_amount": item.invested_amount,
                "realized_profit": None, "unrealized_profit": None, "income_received": None,
                "simple_return": simple_return(item.balance, item.invested_amount).value,
            } for item in positions]
        elif "asset_class" in query:
            rows = class_snapshots(request.user, query["asset_class"], start)
        else:
            rows = list(PortfolioSnapshot.objects.filter(
                user=request.user, **({"snapshot_date__gte": start} if start else {}),
            ))
            for item in rows:
                item.simple_return = simple_return(item.total_balance, item.invested_amount).value
        return Response(SnapshotSerializer(rows, many=True).data)


class InvestmentSyncView(APIView):
    @extend_schema(
        request=SyncRequestSerializer,
        responses={202: SyncResponseSerializer, 404: OpenApiResponse(description="Nenhuma conexão ativa")},
    )
    def post(self, request):
        serializer = SyncRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        connections = BankingConnection.objects.filter(user=request.user).exclude(
            status=BankingConnection.Status.DISCONNECTED
        )
        ids = list(connections.values_list("id", flat=True))
        if not ids:
            return Response({"detail": "Nenhuma conexão bancária ativa."}, status=status.HTTP_404_NOT_FOUND)
        for connection_id in ids:
            sync_connection_investments.delay(connection_id, full=serializer.validated_data["full"])
        return Response({"connections": len(ids)}, status=status.HTTP_202_ACCEPTED)


class B3ImportView(APIView):
    parser_classes = (MultiPartParser,)

    @extend_schema(request=B3ImportRequestSerializer, responses=B3ImportResultSerializer)
    def post(self, request):
        """Importa um extrato da B3. Sem ``confirm``, só devolve o que aconteceria."""
        serializer = B3ImportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        connection = get_object_or_404(
            BankingConnection.objects.exclude(status=BankingConnection.Status.DISCONNECTED),
            user=request.user, id=data["connection"],
        )
        try:
            statement = read_statement(data["file"])
        except StatementError as exc:
            raise ValidationError({"file": [str(exc)]}) from exc
        result = import_statement(connection, statement, data["institutions"], data["confirm"])
        return Response(B3ImportResultSerializer(result).data)
