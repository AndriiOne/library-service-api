from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from borrowings.tests.helpers import sample_borrowing
from users.tests.helpers import sample_user

BORROWING_URL = reverse("borrowings:borrowing-list")


def detail_url(borrowing_id):
    return reverse("borrowings:borrowing-detail", kwargs={"pk": borrowing_id})


class UnauthenticatedBorrowingApiTests(APITestCase):
    def test_unauthenticated_list(self):
        res = self.client.get(BORROWING_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_detail(self):
        res = self.client.get(detail_url(1))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedBorrowingApiTests(APITestCase):
    def setUp(self):
        self.user = sample_user()
        self.client.force_authenticate(user=self.user)

    def test_authenticated_list(self):
        res = self.client.get(BORROWING_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_authenticated_detail(self):
        borrowing = sample_borrowing(
            user=self.user
        )
        res = self.client.get(detail_url(borrowing.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
