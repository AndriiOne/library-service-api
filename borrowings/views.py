from django.db import transaction
from django.db.models import F
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from books.models import Book
from borrowings.models import Borrowing
from borrowings.serializers import (
    BorrowingReadSerializer,
    BorrowingCreateSerializer,
)


class BorrowingViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Borrowing.objects.select_related("book")

    def get_serializer_class(self):
        if self.action == "create":
            return BorrowingCreateSerializer
        return BorrowingReadSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        if not self.request.user.is_staff:
            queryset = queryset.filter(user=self.request.user)
        else:
            user_id = self.request.query_params.get("user_id")

            if user_id is not None:
                if user_id.isdigit():
                    queryset = queryset.filter(user=user_id)
                else:
                    raise ValidationError(
                        {"user_id": "Must be a positive integer."}
                    )

        is_active = self.request.query_params.get("is_active")

        if is_active == "true":
            queryset = queryset.filter(actual_return_date__isnull=True)
        elif is_active == "false":
            queryset = queryset.filter(actual_return_date__isnull=False)

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "is_active",
                type=OpenApiTypes.STR,
                description="true: only active (not returned) borrowings, "
                "false: only returned ones (ex. ?is_active=false)",
            ),
            OpenApiParameter(
                "user_id",
                type=OpenApiTypes.INT,
                description="Admin only: filter by user id (ex. ?user_id=3)",
            ),
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description=(
            "Return a borrowing: sets actual_return_date to today "
            "and increases the book inventory by 1. "
            "Returns 400 if the borrowing is already returned."
        ),
        request=None,
        responses={200: BorrowingReadSerializer},
    )
    @action(
        methods=["POST"],
        detail=True,
        url_path="return",
        permission_classes=[IsAuthenticated],
    )
    def return_borrowing(self, request, pk=None):
        borrowing = self.get_object()

        with transaction.atomic():
            borrowing = Borrowing.objects.select_for_update().get(
                pk=borrowing.pk
            )
            if borrowing.actual_return_date:
                return Response(
                    {"detail": "Borrowing has already been returned."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            borrowing.actual_return_date = timezone.localdate()
            borrowing.save()

            Book.objects.filter(pk=borrowing.book.pk).update(
                inventory=F("inventory") + 1
            )

        borrowing.book.refresh_from_db()
        serializer = BorrowingReadSerializer(borrowing)

        return Response(serializer.data, status=status.HTTP_200_OK)
