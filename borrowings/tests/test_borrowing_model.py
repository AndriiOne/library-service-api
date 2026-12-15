from django.db.utils import IntegrityError
from django.test import TestCase

from borrowings.tests.helpers import sample_borrowing


class TestBorrowingModel(TestCase):
    def test_valid_borrowing_without_actual_return_date(self):
        borrowing = sample_borrowing()
        self.assertIsNone(borrowing.actual_return_date)

    def test_expected_return_date_same_as_borrow_date(self):
        with self.assertRaises(IntegrityError):
            sample_borrowing(
                borrow_date="2023-02-01",
                expected_return_date="2023-02-01",
            )

    def test_actual_return_date_before_borrow_date(self):
        with self.assertRaises(IntegrityError):
            sample_borrowing(
                borrow_date="2023-01-01",
                expected_return_date="2023-02-01",
                actual_return_date="2022-01-01",
            )
