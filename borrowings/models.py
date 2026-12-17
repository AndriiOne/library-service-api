from datetime import date

from django.conf import settings
from django.db import models


class Borrowing(models.Model):
    borrow_date = models.DateField(default=date.today)
    expected_return_date = models.DateField()
    actual_return_date = models.DateField(null=True, blank=True)
    book = models.ForeignKey("books.Book", on_delete=models.CASCADE)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    actual_return_date__gte=models.F("borrow_date")
                ),
                name="actual_return_date_after_borrow_date",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    expected_return_date__gt=models.F("borrow_date")
                ),
                name="expected_return_date_after_borrow_date",
            ),
        ]
        ordering = ["borrow_date"]

    def __str__(self):
        return f"The book {self.book.title} was borrowed {self.borrow_date}"
