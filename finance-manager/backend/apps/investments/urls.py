from django.urls import path

from .views import (
    B3ImportView,
    InvestmentDetailView, InvestmentListView, InvestmentSummaryView, InvestmentSyncView,
    InvestmentTransactionListView, ProfitabilityView, SnapshotListView,
)

urlpatterns = [
    path("", InvestmentListView.as_view(), name="investments"),
    path("summary/", InvestmentSummaryView.as_view(), name="investments-summary"),
    path("profitability/", ProfitabilityView.as_view(), name="investments-profitability"),
    path("snapshots/", SnapshotListView.as_view(), name="investments-snapshots"),
    path("sync/", InvestmentSyncView.as_view(), name="investments-sync"),
    path("import/b3/", B3ImportView.as_view(), name="investments-import-b3"),
    path("<int:investment_id>/", InvestmentDetailView.as_view(), name="investment-detail"),
    path("<int:investment_id>/transactions/", InvestmentTransactionListView.as_view(), name="investment-transactions"),
]
