from django.urls import path

from .views import (
    BankingConnectionDetailView,
    BankingConnectionListView,
    CompleteConnectionView,
    ConnectTokenView,
    DisconnectConnectionView,
    PluggyWebhookView,
    SyncConnectionView,
)

urlpatterns = [
    path("connect-token/", ConnectTokenView.as_view(), name="pluggy-connect-token"),
    path("connections/", BankingConnectionListView.as_view(), name="banking-connections"),
    path("connections/complete/", CompleteConnectionView.as_view(), name="banking-complete"),
    path("connections/<int:connection_id>/", BankingConnectionDetailView.as_view(), name="banking-connection-detail"),
    path("connections/<int:connection_id>/disconnect/", DisconnectConnectionView.as_view(), name="banking-connection-disconnect"),
    path("connections/<int:connection_id>/sync/", SyncConnectionView.as_view(), name="banking-connection-sync"),
    path("webhooks/pluggy/", PluggyWebhookView.as_view(), name="pluggy-webhook"),
]
