"""Сериализаторы приложения users для управления профилями пользователей."""

from rest_framework import serializers

from users.models import User


class UserSerializer(serializers.ModelSerializer[User]):
    """Сериализатор для просмотра и редактирования профиля пользователя."""

    class Meta:
        """Метаданные сериализатора пользователя."""

        model = User
        fields = ("id", "email", "first_name", "last_name", "phone", "city", "avatar")
