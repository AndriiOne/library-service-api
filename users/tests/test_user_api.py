from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

REGISTER_URL = reverse("users:create")
TOKEN_URL = reverse("users:token_obtain_pair")
TOKEN_REFRESH_URL = reverse("users:token_refresh")
ME_URL = reverse("users:manage")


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

    def test_register_weak_password_returns_400(self):
        res = self.client.post(
            REGISTER_URL,
            {
                "email": "test@example.com",
                "password": "12345678",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(
            "password", res.data, "Expected a validation error for password"
        )
        self.assertFalse(
            get_user_model().objects.exists(), "User should not be created"
        )


class TokenTests(APITestCase):
    def setUp(self):
        self.email = "user@user.com"
        self.password = "testpass123"
        get_user_model().objects.create_user(self.email, self.password)

    def test_get_token_pair(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": self.password}
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)

    def test_wrong_password_returns_401(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": "123"}
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": self.password}
        )
        refresh = res.data["refresh"]

        res = self.client.post(TOKEN_REFRESH_URL, {"refresh": refresh})

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)


class MeTests(APITestCase):
    def setUp(self):
        self.email = "user@user.com"
        self.password = "testpass123"
        get_user_model().objects.create_user(self.email, self.password)

    def test_me_with_token(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": self.password}
        )

        access = res.data["access"]
        self.client.credentials(HTTP_AUTHORIZE=f"Bearer {access}")

        res = self.client.get(ME_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["email"], self.email)

    def test_me_without_token_returns_401(self):
        res = self.client.get(ME_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_with_invalid_token_returns_401(self):
        self.client.credentials(HTTP_AUTHORIZE="Bearer abc")
        res = self.client.get(ME_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_password(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": self.password}
        )
        access = res.data["access"]

        self.client.credentials(HTTP_AUTHORIZE=f"Bearer {access}")

        res = self.client.patch(ME_URL, {"password": "newpass123"})

        self.assertEqual(res.status_code, status.HTTP_200_OK)

        user = get_user_model().objects.get(email=self.email)

        self.assertTrue(user.check_password("newpass123"))
