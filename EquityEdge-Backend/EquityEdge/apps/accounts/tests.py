from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import User


class AuthApiTests(APITestCase):
    def test_register_returns_token_and_selected_role(self):
        response = self.client.post(
            reverse("auth-register"),
            {
                "name": "New Agent",
                "email": "new-agent@example.com",
                "password": "agent12345",
                "role": User.Role.AGENT,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["user"]["role"], User.Role.AGENT)
        self.assertTrue(Token.objects.filter(user__email="new-agent@example.com").exists())

    def test_login_returns_token_and_user_payload(self):
        user = User.objects.create_user(
            email="customer@example.com",
            password="customer123",
            full_name="Customer User",
            role=User.Role.CUSTOMER,
        )

        response = self.client.post(
            reverse("auth-login"),
            {
                "email": user.email,
                "password": "customer123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["user"]["email"], user.email)

# Create your tests here.
