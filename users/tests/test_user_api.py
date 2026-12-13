from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

REGISTER_URL = reverse("users:create")


class RegisterTests(APITestCase):
    def test_register_user(self):
        payload = {"email": "user@test.com", "password": "testpass123"}

        res = self.client.post(REGISTER_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        user = get_user_model().objects.get(email=payload["email"])

        self.assertTrue(user.check_password(payload["password"]))
        self.assertNotIn("password", res.data)

    def test_register_short_password_returns_400(self):
        res = self.client.post(
            REGISTER_URL, {"email": "test123@email.com", "password": "123"}
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(
            "password", res.data, "Expected a validation error for password"
        )
        self.assertFalse(
            get_user_model().objects.exists(), "User should not be created"
        )

    def test_register_user_cannot_set_is_staff(self):
        payload = {
            "email": "user@user.com",
            "password": "testpass123",
            "is_staff": True,
        }

        res = self.client.post(REGISTER_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        user = get_user_model().objects.get(email=payload["email"])

        self.assertFalse(user.is_staff)
