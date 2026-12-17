from django.urls import path

from .views import BankAccountListView

urlpatterns = [
    path("", BankAccountListView.as_view(), name="bank-accounts"),
]
