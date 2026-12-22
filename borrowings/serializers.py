from datetime import date

from django.db import transaction
from django.db.models import F
from rest_framework import serializers

from books.models import Book
from books.serializers import BookSerializer
from borrowings.models import Borrowing


class BorrowingReadSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)

    class Meta:
        model = Borrowing
        fields = [
            "id",
            "borrow_date",
            "expected_return_date",
            "actual_return_date",
            "book",
            "user",
        ]


class BorrowingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Borrowing
        fields = [
            "id",
            "book",
            "expected_return_date",
        ]

    def validate_book(self, value):
        if value.inventory == 0:
            raise serializers.ValidationError("Book is not available")
        return value

    def validate_expected_return_date(self, value):
        if value <= date.today():
            raise serializers.ValidationError(
                "Expected return date must be at least tomorrow"
            )
        return value

    def create(self, validated_data):
        with transaction.atomic():
            book = Book.objects.select_for_update().get(
                pk=validated_data["book"].pk
            )
            if book.inventory == 0:
                raise serializers.ValidationError(
                    {"book": "Book is not available"}
                )
            borrowing = Borrowing.objects.create(**validated_data)
            Book.objects.filter(pk=borrowing.book.pk).update(
                inventory=F("inventory") - 1
            )
            return borrowing
