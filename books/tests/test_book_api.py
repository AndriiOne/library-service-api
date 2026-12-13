from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from books.models import Book
from books.tests.helpers import (
    sample_book,
)
from books.serializers import BookSerializer

BOOK_URL = reverse("books:book-list")


def detail_url(book_id):
    return reverse("books:book-detail", args=[book_id])


class BookApiTests(APITestCase):
    def setUp(self):
        self.payload = dict(
            title="New Book",
            author="New Author",
            cover=Book.TypeOfCover.HARD,
            inventory=10,
            daily_fee=5.00,
        )

    def test_book_list(self):
        book_1 = sample_book()
        book_2 = sample_book(title="Dandy")
        book_3 = sample_book(title="Candy")

        res = self.client.get(BOOK_URL)

        books = [book_3.title, book_2.title, book_1.title]

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 3)
        self.assertListEqual(books, [book["title"] for book in res.data])

    def test_book_detail(self):
        book = sample_book()
        res = self.client.get(detail_url(book.id))

        book_ser = BookSerializer(book)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, book_ser.data)

    def test_book_create(self):
        payload = {
            "title": "New Book",
            "author": "New Author",
            "cover": Book.TypeOfCover.HARD,
            "inventory": 10,
            "daily_fee": 5.00,
        }
        res = self.client.post(BOOK_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        new_book = Book.objects.get(id=res.data["id"])

        for key, value in payload.items():
            self.assertEqual(value, getattr(new_book, key))

    def test_book_full_update(self):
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

    def test_book_partial_update(self):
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

    def test_book_delete(self):
        book = sample_book()

        res = self.client.delete(detail_url(book.id))

        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

        books = Book.objects.filter(id=book.id)

        self.assertFalse(books.exists(), "Book was not deleted")

    def test_book_negative_inventory(self):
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

    def test_create_book_invalid_daily_fee(self):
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
