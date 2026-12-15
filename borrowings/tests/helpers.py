from datetime import date, timedelta

from books.tests.helpers import sample_book
from borrowings.models import Borrowing
from users.tests.helpers import sample_user


def sample_borrowing(**params):
    today = date.today()
    some_days_after = today + timedelta(days=5)

    defaults = {
        "borrow_date": today,
        "expected_return_date": some_days_after,
    }

    if "book" not in params:
        params["book"] = sample_book()

    if "user" not in params:
        params["user"] = sample_user()

    defaults.update(params)

    return Borrowing.objects.create(**defaults)
