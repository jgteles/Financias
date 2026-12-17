from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import BankingConnection

User = get_user_model()


class PluggyIntegrationTests(APITestCase):
    def setUp(self):
        self.password = "SenhaSegura123!"
        self.user = User.objects.create_user(
            email="banco@example.com",
            username="banco",
            password=self.password,
        )
        login = self.client.post("/api/v1/auth/login/", {
            "email": self.user.email,
            "password": self.password,
        }, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    @patch("apps.banking.views.PluggyClient.create_connect_token", return_value="sandbox-token")
    def test_create_connect_token(self, create_connect_token):
        response = self.client.post("/api/v1/banking/connect-token/", {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["connect_token"], "sandbox-token")
        create_connect_token.assert_called_once_with(self.user.id)

    @patch("apps.banking.views.sync_banking_connection.delay")
    def test_complete_connection_is_isolated_by_user(self, sync_delay):
        response = self.client.post("/api/v1/banking/connections/complete/", {
            "item_id": "pluggy-item-123",
            "institution_name": "Instituição Sandbox",
        }, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        connection = BankingConnection.objects.get(item_id="pluggy-item-123")
        self.assertEqual(connection.user, self.user)
        sync_delay.assert_called_once_with(connection.id)

    def test_connection_list_does_not_expose_another_user(self):
        other = User.objects.create_user(email="outro@example.com", username="outro", password="SenhaSegura123!")
        BankingConnection.objects.create(user=other, item_id="outro-item")

        response = self.client.get("/api/v1/banking/connections/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    @patch("apps.banking.views.sync_banking_connection.delay")
    def test_sync_connection_requires_ownership(self, sync_delay):
        other = User.objects.create_user(email="outro2@example.com", username="outro2", password="SenhaSegura123!")
        connection = BankingConnection.objects.create(user=other, item_id="privado-item")

        response = self.client.post(f"/api/v1/banking/connections/{connection.id}/sync/", {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        sync_delay.assert_not_called()
