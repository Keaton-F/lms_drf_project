"""Контроллеры приложения users для работы с профилями пользователей."""

from rest_framework import generics

from users.models import User
from users.serializers import UserSerializer


class UserUpdateAPIView(generics.RetrieveUpdateAPIView[User]):
    """Generic-контроллер для просмотра и редактирования профиля пользователя."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
