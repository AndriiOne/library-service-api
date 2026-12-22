from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from books.models import Book
from books.serializers import BookSerializer
from books.tests.helpers import (
    sample_book,
)
from borrowings.tests.helpers import sample_borrowing

BOOK_URL = reverse("books:book-list")


def detail_url(book_id):
    return reverse("books:book-detail", args=[book_id])


class UnauthenticatedBookApiTests(APITestCase):
    def setUp(self):
        self.payload = dict(
            title="New Book",
            author="New Author",
            cover=Book.TypeOfCover.HARD,
            inventory=10,
            daily_fee=5.00,
        )

    def test_list_books(self):
        book_1 = sample_book()
        book_2 = sample_book(title="Dandy")
        book_3 = sample_book(title="Candy")

        res = self.client.get(BOOK_URL)

        books = [book_3.title, book_2.title, book_1.title]

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data["results"]), 3)
        self.assertListEqual(
            books, [book["title"] for book in res.data["results"]]
        )

    def test_retrieve_book(self):
        book = sample_book()
        res = self.client.get(detail_url(book.id))

        book_ser = BookSerializer(book)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, book_ser.data)

    def test_create_book_unauthorized(self):
        res = self.client.post(BOOK_URL, self.payload)

        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Book.objects.exists(), "Book should not be created")


class AuthenticatedBookApiTests(APITestCase):
    def setUp(self):
        self.payload = dict(
            title="New Book",
            author="New Author",
            cover=Book.TypeOfCover.HARD,
            inventory=10,
            daily_fee=5.00,
        )
        self.user = get_user_model().objects.create_user(
            email="test@test.com",
            password="testpass",
        )
        self.client.force_authenticate(self.user)

    def test_create_book_forbidden(self):
        res = self.client.post(BOOK_URL, self.payload)

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Book.objects.exists(), "Book should not be created")


class AdminBookApiTests(APITestCase):
    def setUp(self):
        self.payload = dict(
            title="New Book",
            author="New Author",
            cover=Book.TypeOfCover.HARD,
            inventory=10,
            daily_fee=5.00,
        )
        self.user = get_user_model().objects.create_user(
            email="admin@admin.com", password="testpass", is_staff=True
        )
        self.client.force_authenticate(self.user)

    def test_create_book(self):
        res = self.client.post(BOOK_URL, self.payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        new_book = Book.objects.get(id=res.data["id"])

        for key, value in self.payload.items():
            self.assertEqual(value, getattr(new_book, key))

    def test_update_book(self):
        book = sample_book()

        payload = {
            "title": "New Book",
            "author": "New Author",
            "cover": Book.TypeOfCover.SOFT,
            "inventory": 11,
            "daily_fee": 5.00,
        }

        res = self.client.put(detail_url(book.id), payload)

        self.assertEqual(res.status_code, status.HTTP_200_OK)

        new_book = Book.objects.get(id=res.data["id"])

        for key, value in payload.items():
            self.assertEqual(value, getattr(new_book, key))

    def test_partial_update_book(self):
        book = sample_book()
        def_author = book.author

        payload = {
            "title": "New Book",
        }
        res = self.client.patch(detail_url(book.id), payload)

        self.assertEqual(res.status_code, status.HTTP_200_OK)

        book.refresh_from_db()

        self.assertEqual(book.title, payload["title"])
        self.assertEqual(book.author, def_author)

    def test_delete_book(self):
        book = sample_book()

        res = self.client.delete(detail_url(book.id))

        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

        books = Book.objects.filter(id=book.id)

        self.assertFalse(books.exists(), "Book was not deleted")

    def test_create_book_negative_inventory(self):
        invalid_payload = self.payload | {
            "inventory": -5,
        }
        res = self.client.post(BOOK_URL, invalid_payload)

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(
            "inventory", res.data, "Expected a validation error for inventory"
        )
        self.assertFalse(Book.objects.exists(), "Book should not be created")

    def test_create_book_invalid_cover(self):
        invalid_payload = self.payload | {
            "cover": "MEDIUM",
        }
        res = self.client.post(BOOK_URL, invalid_payload)

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(
            "cover", res.data, "Expected a validation error for cover"
        )
        self.assertFalse(Book.objects.exists(), "Book should not be created")

    def test_create_book_negative_daily_fee(self):
        invalid_payload = self.payload | {
            "daily_fee": -1,
        }
        res = self.client.post(BOOK_URL, invalid_payload)

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(
            "daily_fee", res.data, "Expected a validation error for daily fee"
        )
        self.assertFalse(Book.objects.exists(), "Book should not be created")

    def test_create_book_without_title(self):
        invalid_payload = self.payload.copy()
        invalid_payload.pop("title")

        res = self.client.post(BOOK_URL, invalid_payload)

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(
            "title", res.data, "Expected a validation error for title"
        )
        self.assertFalse(Book.objects.exists(), "Book should not be created")

    def test_delete_book_with_borrowings_returns_409(self):
        book = sample_book()
        sample_borrowing(book=book)

        res = self.client.delete(detail_url(book.id))

        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(
            Book.objects.filter(id=book.id).exists(),
            "Book with borrowings should not be deleted",
        )
