"""Сериализаторы приложения users для управления профилями и платежами пользователей."""

from typing import Any

from rest_framework import serializers

from users.models import Payment, User


class PaymentSerializer(serializers.ModelSerializer[Payment]):
    """Сериализатор для модели платежей."""

    class Meta:
        """Метаданные сериализатора платежей."""

        model = Payment
        fields = "__all__"


class UserSerializer(serializers.ModelSerializer[User]):
    """Полный сериализатор профиля пользователя (для регистрации и просмотра/редактирования своего профиля)."""

    payments = PaymentSerializer(many=True, read_only=True)
    password = serializers.CharField(write_only=True, required=True)

    class Meta:
        """Метаданные полного сериализатора пользователя."""

        model = User
        fields = ("id", "email", "password", "first_name", "last_name", "phone", "city", "avatar", "payments")

    def create(self, validated_data: dict[str, Any]) -> User:
        """Создает нового пользователя с корректным хэшированием пароля."""
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance: User, validated_data: dict[str, Any]) -> User:
        """Обновляет профиль пользователя, корректно хэшируя пароль при его изменении."""
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class UserPublicSerializer(serializers.ModelSerializer[User]):
    """Публичный сериализатор профиля пользователя для просмотра другими пользователями."""

    class Meta:
        """Метаданные публичного сериализатора пользователя."""

        model = User
        fields = ("id", "email", "first_name", "phone", "city", "avatar")
