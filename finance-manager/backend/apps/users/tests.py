from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AuthenticationTests(APITestCase):
    def setUp(self):
        self.password = "SenhaSegura123!"
        self.user = User.objects.create_user(
            email="usuario@example.com",
            username="usuario",
            password=self.password,
            first_name="Usuário",
        )

    def test_register_user(self):
        response = self.client.post("/api/v1/auth/register/", {
            "email": "novo@example.com",
            "username": "novo",
            "password": "OutraSenhaSegura123!",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertFalse(User.objects.get(email="novo@example.com").is_superuser)

    def test_login_with_email(self):
        response = self.client.post("/api/v1/auth/login/", {
            "email": "usuario@example.com",
            "password": self.password,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_profile_requires_authentication(self):
        response = self.client.get("/api/v1/auth/profile/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_profile_and_update(self):
        login = self.client.post("/api/v1/auth/login/", {
            "email": "usuario@example.com",
            "password": self.password,
        }, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

        response = self.client.get("/api/v1/auth/profile/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], "usuario@example.com")

        update = self.client.patch("/api/v1/auth/profile/", {"first_name": "Maria"}, format="json")
        self.assertEqual(update.status_code, status.HTTP_200_OK)
        self.assertEqual(update.data["first_name"], "Maria")

    def test_password_change(self):
        login = self.client.post("/api/v1/auth/login/", {
            "email": "usuario@example.com",
            "password": self.password,
        }, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

        response = self.client.post("/api/v1/auth/password/change/", {
            "current_password": self.password,
            "new_password": "NovaSenhaSegura456!",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
