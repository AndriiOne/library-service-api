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
        self.assertEqual(res.data["results"], serializer.data)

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

    def test_list_shows_only_own_borrowings(self):
        user_2 = sample_user(
            email="user_2@example.com",
        )
        borrowing_1 = sample_borrowing(user=self.user)
        borrowing_2 = sample_borrowing(user=user_2)
        res = self.client.get(BORROWING_URL)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data["results"]), 1)
        self.assertEqual(res.data["results"][0]["id"], borrowing_1.id)

    def test_retrieve_other_user_borrowing_returns_404(self):
        other_user = sample_user(
            email="user_2@example.com",
        )
        borrowing = sample_borrowing(user=other_user)
        res = self.client.get(detail_url(borrowing.id))
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_filter_is_active(self):
        borrowing = sample_borrowing(user=self.user)
        borrowing_2 = sample_borrowing(
            user=self.user, actual_return_date=date.today()
        )

        res = self.client.get(f"{BORROWING_URL}?is_active=true")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data["results"]), 1)
        self.assertEqual(res.data["results"][0]["id"], borrowing.id)

    def test_filter_is_active_false(self):
        active_borrowing = sample_borrowing(user=self.user)
        returned_borrowing = sample_borrowing(
            user=self.user, actual_return_date=date.today()
        )

        res = self.client.get(f"{BORROWING_URL}?is_active=false")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data["results"]), 1)
        self.assertEqual(res.data["results"][0]["id"], returned_borrowing.id)

    def test_user_id_param_ignored_for_regular_user(self):
        other_user = sample_user(
            email="user_2@example.com",
        )
        other_borrowing = sample_borrowing(user=other_user)
        own_borrowing = sample_borrowing(user=self.user)

        res = self.client.get(f"{BORROWING_URL}?user_id={other_user.id}")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data["results"]), 1)
        self.assertEqual(res.data["results"][0]["id"], own_borrowing.id)

    def test_return_borrowing(self):
        borrowing = sample_borrowing(user=self.user)

        res = self.client.post(f"{BORROWING_URL}{borrowing.id}/return/")

        self.assertEqual(res.status_code, status.HTTP_200_OK)

        borrowing.refresh_from_db()
        self.assertEqual(borrowing.actual_return_date, date.today())

    def test_return_borrowing_twice(self):
        borrowing = sample_borrowing(user=self.user)

        res = self.client.post(f"{BORROWING_URL}{borrowing.id}/return/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        res = self.client.post(f"{BORROWING_URL}{borrowing.id}/return/")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_return_increases_inventory(self):
        book = sample_book()
        borrowing = sample_borrowing(user=self.user, book=book)

        res = self.client.post(f"{BORROWING_URL}{borrowing.id}/return/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        book.refresh_from_db()
        self.assertEqual(book.inventory, 11)


class AdminBorrowingApiTests(APITestCase):
    def setUp(self):
        self.user = sample_user(is_staff=True, email="admin@example.com")
        self.client.force_authenticate(self.user)

    def test_admin_sees_all_borrowings(self):
        borrowing = sample_borrowing(user=self.user)
        other_borrowing = sample_borrowing(user=sample_user())

        res = self.client.get(BORROWING_URL)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data["results"]), 2)

    def test_admin_filter_by_user_id(self):
        other_user = sample_user(
            email="user_2@example.com",
        )
        borrowing = sample_borrowing(user=self.user)
        other_borrowing = sample_borrowing(user=other_user)

        res = self.client.get(f"{BORROWING_URL}?user_id={other_user.id}")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data["results"]), 1)
        self.assertEqual(res.data["results"][0]["id"], other_borrowing.id)

    def test_admin_invalid_user_id_returns_400(self):
        res = self.client.get(f"{BORROWING_URL}?user_id=invalid")

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("user_id", res.data)
