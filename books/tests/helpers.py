from books.models import Book


def sample_book(**params):
    defaults = {
        "title": "Sample Book",
        "author": "Sample Author",
        "cover": Book.TypeOfCover.HARD,
        "inventory": 10,
        "daily_fee": 10,
    }
    defaults.update(params)

    return Book.objects.create(**defaults)
