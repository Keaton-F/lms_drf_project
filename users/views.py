"""Контроллеры приложения users для работы с профилями и платежами пользователей."""

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics

from users.models import Payment, User
from users.serializers import PaymentSerializer, UserSerializer


class UserUpdateAPIView(generics.RetrieveUpdateAPIView[User]):
    """Generic-контроллер для просмотра и редактирования профиля пользователя."""

    queryset = User.objects.all()
    serializer_class = UserSerializer


class PaymentListAPIView(generics.ListAPIView[Payment]):
    """Generic-контроллер для вывода списка платежей с фильтрацией и сортировкой."""

    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ("paid_course", "paid_lesson", "payment_method")
    ordering_fields = ("payment_date",)
