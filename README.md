# Library Service API

REST API for a library: readers borrow books and return them, and the service keeps the book inventory up to date. Built with Django REST Framework as a practice project at Mate Academy.

## Features

- **Books**: anyone can list and view books; only admins can create, update and delete them.
- **Users**: registration with email and password, JWT authentication, a `me` endpoint to view and update your profile.
- **Borrowings**:
  - borrow a book: checks that the book is in stock and decreases its inventory in one transaction;
  - list and detail: regular users see only their own borrowings, admins see all of them;
  - filters: `?is_active=true` (not returned yet) and `?user_id=<id>` (admins only);
  - return a book: `POST /api/borrowings/<id>/return/` sets the return date and increases the inventory; a borrowing cannot be returned twice.
- API documentation with Swagger UI and Redoc.

## Tech stack

Python 3.15, Django 6.1, Django REST Framework, PostgreSQL 16, Docker and Docker Compose, Simple JWT, drf-spectacular, coverage.

## Getting started

You need Docker and Docker Compose.

```bash
git clone https://github.com/AndriiOne/library-service-api.git
cd library-service-api
cp .env.sample .env   # fill in your own values
docker compose up --build
```

Migrations run automatically on start. Create an admin user:

```bash
docker compose exec app python manage.py createsuperuser
```

The API is available at http://127.0.0.1:8000/api/.

## Authentication

1. Register: `POST /api/users/` with `email` and `password`.
2. Get tokens: `POST /api/users/token/` returns `access` and `refresh`.
3. Send the access token in the **`Authorize`** header (not `Authorization`):

```
Authorize: Bearer <access token>
```

The access token is valid for 10 minutes. Get a new one at `POST /api/users/token/refresh/`.

In Swagger UI, click **Authorize** and enter `Bearer <access token>`.

## API documentation

- Swagger UI: http://127.0.0.1:8000/api/doc/swagger/
- Redoc: http://127.0.0.1:8000/api/doc/redoc/
- OpenAPI schema: http://127.0.0.1:8000/api/schema/

## Endpoints

| Method | URL | Description | Access |
|---|---|---|---|
| GET | `/api/books/` | List books | Anyone |
| POST | `/api/books/` | Create a book | Admin |
| GET | `/api/books/<id>/` | Book details | Anyone |
| PUT, PATCH, DELETE | `/api/books/<id>/` | Update or delete a book | Admin |
| POST | `/api/users/` | Register | Anyone |
| POST | `/api/users/token/` | Get a JWT pair | Anyone |
| POST | `/api/users/token/refresh/` | Refresh the access token | Anyone |
| GET, PUT, PATCH | `/api/users/me/` | Your profile | Authenticated |
| GET | `/api/borrowings/` | List borrowings (`?is_active=true`; `?user_id=<id>` for admins) | Authenticated |
| POST | `/api/borrowings/` | Borrow a book | Authenticated |
| GET | `/api/borrowings/<id>/` | Borrowing details | Owner or admin |
| POST | `/api/borrowings/<id>/return/` | Return a book | Owner or admin |

## Tests and coverage

```bash
docker compose run --rm app python manage.py test
docker compose run --rm app sh -c "coverage run manage.py test && coverage report"
```

Test coverage of the project code is 96% (migrations and tests are excluded).

## Roadmap

- Telegram notifications about new borrowings
- Daily check for overdue borrowings (Celery)
- Payments with Stripe
