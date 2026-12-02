"""Сериализаторы приложения users для управления профилями и платежами пользователей."""

from rest_framework import serializers

from users.models import Payment, User


class PaymentSerializer(serializers.ModelSerializer[Payment]):
    """Сериализатор для модели платежей."""

    class Meta:
        """Метаданные сериализатора платежей."""

        model = Payment
        fields = "__all__"


class UserSerializer(serializers.ModelSerializer[User]):
    """Сериализатор для просмотра и редактирования профиля пользователя с историей платежей."""

    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        """Метаданные сериализатора пользователя."""

        model = User
        fields = ("id", "email", "first_name", "last_name", "phone", "city", "avatar", "payments")
