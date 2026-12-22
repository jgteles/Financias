from django.urls import path

from .views import BankTransactionDetailView, BankTransactionListView

urlpatterns = [
    path("", BankTransactionListView.as_view(), name="bank-transactions"),
    path("<int:transaction_id>/", BankTransactionDetailView.as_view(), name="bank-transaction-detail"),
]
