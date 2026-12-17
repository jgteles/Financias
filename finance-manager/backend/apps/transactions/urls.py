from django.urls import path

from .views import BankTransactionListView

urlpatterns = [
    path("", BankTransactionListView.as_view(), name="bank-transactions"),
]
