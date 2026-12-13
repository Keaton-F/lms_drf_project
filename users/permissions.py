"""Кастомные классы разрешений (Permissions) для разграничения прав доступа."""

from typing import Any

from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView


class IsModer(permissions.BasePermission):
    """Проверяет, состоит ли пользователь в группе модераторов."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Возвращает True, если пользователь входит в группу moderators."""
        return bool(request.user and request.user.groups.filter(name="moderators").exists())

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        """Проверяет на уровне объекта, входит ли пользователь в группу moderators."""
        return self.has_permission(request, view)


class IsOwner(permissions.BasePermission):
    """Проверяет, является ли текущий пользователь владельцем объекта."""

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        """Возвращает True, если владелец объекта совпадает с текущим пользователем."""
        return bool(obj.owner == request.user)


class IsCurrentUser(permissions.BasePermission):
    """Проверяет, обращается ли пользователь к своему собственному профилю."""

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        """Возвращает True, если редактируемый профиль принадлежит текущему пользователю."""
        return bool(obj == request.user)
