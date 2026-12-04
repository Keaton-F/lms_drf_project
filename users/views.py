"""Контроллеры приложения users для работы с профилями и платежами пользователей."""

from typing import Any

from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import filters, generics, serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.views import APIView

from users.models import Payment, User
from users.permissions import IsCurrentUser
from users.serializers import PaymentSerializer, UserPublicSerializer, UserSerializer
from users.services import (
    create_stripe_price,
    create_stripe_product,
    create_stripe_session,
    retrieve_stripe_session,
)


class UserCreateAPIView(generics.CreateAPIView[User]):
    """Generic-контроллер для регистрации нового пользователя."""

    serializer_class = UserSerializer
    permission_classes = [AllowAny]


class UserListAPIView(generics.ListAPIView[User]):
    """Generic-контроллер для просмотра списка пользователей (общая информация)."""

    queryset = User.objects.all()
    serializer_class = UserPublicSerializer


class UserRetrieveAPIView(generics.RetrieveAPIView[User]):
    """Generic-контроллер для просмотра профиля пользователя (полного для себя, общего для других)."""

    queryset = User.objects.all()

    def get_serializer_class(self) -> type[serializers.BaseSerializer[User]]:
        """Выбирает полный или публичный сериализатор в зависимости от владельца профиля."""
        if str(self.kwargs.get("pk")) == str(self.request.user.pk):
            return UserSerializer
        return UserPublicSerializer


class UserUpdateAPIView(generics.UpdateAPIView[User]):
    """Generic-контроллер для редактирования собственного профиля пользователя."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsCurrentUser]


class UserDestroyAPIView(generics.DestroyAPIView[User]):
    """Generic-контроллер для удаления собственного профиля пользователя."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsCurrentUser]


class PaymentListAPIView(generics.ListAPIView[Payment]):
    """Generic-контроллер для вывода списка платежей с фильтрацией и сортировкой."""

    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ("paid_course", "paid_lesson", "payment_method")
    ordering_fields = ("payment_date",)


class PaymentCreateAPIView(generics.CreateAPIView[Payment]):
    """Generic-контроллер для создания платежа и генерации ссылки на оплату через Stripe."""

    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer: BaseSerializer[Payment]) -> None:
        """Создает продукт, цену и сессию в Stripe, сохраняя ссылку и ID сессии в платеже."""
        payment = serializer.save(user=self.request.user)
        if payment.payment_method == Payment.PAYMENT_TRANSFER:
            product_name = (
                payment.paid_course.title
                if payment.paid_course
                else (payment.paid_lesson.title if payment.paid_lesson else "Оплата обучения")
            )
            product_id = create_stripe_product(product_name)
            price_id = create_stripe_price(payment.amount, product_id)
            session_id, payment_link = create_stripe_session(price_id)
            payment.session_id = session_id
            payment.payment_link = payment_link
            payment.save()


class PaymentStatusAPIView(APIView):
    """Контроллер для проверки статуса оплаты в Stripe по ID платежа в системе."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Проверка статуса платежа в Stripe",
        description=(
            "Запрашивает актуальный статус сессии в Stripe по ID платежа и синхронизирует его с моделью Payment."
        ),
        responses={
            200: inline_serializer(
                name="PaymentStatusResponse",
                fields={
                    "payment_id": serializers.IntegerField(),
                    "session_id": serializers.CharField(),
                    "status": serializers.CharField(),
                    "payment_status": serializers.CharField(),
                },
            ),
            400: OpenApiResponse(description="У платежа отсутствует session_id Stripe"),
            404: OpenApiResponse(description="Платеж не найден"),
        },
    )
    def get(self, request: Request, pk: int, *args: Any, **kwargs: Any) -> Response:
        """Возвращает актуальный статус платежа из Stripe и обновляет запись в базе данных."""
        payment = get_object_or_404(Payment, pk=pk)
        if not payment.session_id:
            return Response(
                {"detail": "Для данного платежа не создана сессия Stripe."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        stripe_data = retrieve_stripe_session(payment.session_id)
        payment.payment_status = stripe_data["payment_status"]
        payment.save()

        return Response(
            {
                "payment_id": payment.pk,
                "session_id": payment.session_id,
                "status": stripe_data["status"],
                "payment_status": payment.payment_status,
            },
            status=status.HTTP_200_OK,
        )
