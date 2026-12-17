from datetime import timedelta, date

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from books.tests.helpers import sample_book
from borrowings.models import Borrowing
from borrowings.serializers import BorrowingReadSerializer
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
        sample_borrowing(user=self.user)
        sample_borrowing(
            user=self.user, borrow_date=date.today() - timedelta(days=1)
        )

        res = self.client.get(BORROWING_URL)
        borrowings = Borrowing.objects.all()
        serializer = BorrowingReadSerializer(borrowings, many=True)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, serializer.data)

    def test_authenticated_detail(self):
        borrowing = sample_borrowing(user=self.user)
        res = self.client.get(detail_url(borrowing.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, BorrowingReadSerializer(borrowing).data)

    def test_authenticated_create(self):
        book = sample_book()
        payload = {
            "book": book.id,
            "expected_return_date": date.today() + timedelta(days=1),
        }

        res = self.client.post(BORROWING_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        borrowing = Borrowing.objects.get(id=res.data["id"])

        self.assertEqual(borrowing.user, self.user)

    def test_create_when_inventory_is_zero(self):
        book = sample_book(inventory=0)
        payload = {
            "book": book.id,
            "expected_return_date": date.today() + timedelta(days=1),
        }

        res = self.client.post(BORROWING_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(
            Borrowing.objects.exists(),
            "Borrowing object should not be created when inventory is zero",
        )

    def test_create_decreases_inventory(self):
        book = sample_book()
        payload = {
            "book": book.id,
            "expected_return_date": date.today() + timedelta(days=1),
        }
        res = self.client.post(BORROWING_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        book.refresh_from_db()

        self.assertEqual(book.inventory, 9)

    def test_create_with_expected_return_date_today(self):
        book = sample_book()
        payload = {
            "book": book.id,
            "expected_return_date": date.today(),
        }
        res = self.client.post(BORROWING_URL, payload)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(
            Borrowing.objects.exists(),
            "Borrowing object should not be created when expected return date is today",
        )
