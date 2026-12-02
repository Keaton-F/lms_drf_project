"""Контроллеры приложения users для работы с профилями и платежами пользователей."""

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, serializers
from rest_framework.permissions import AllowAny, IsAuthenticated

from users.models import Payment, User
from users.permissions import IsCurrentUser
from users.serializers import PaymentSerializer, UserPublicSerializer, UserSerializer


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
