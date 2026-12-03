"""Контроллеры приложения materials (ViewSet для курсов и Generics для уроков)."""

from typing import Any

from django.db.models import QuerySet
from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.serializers import BaseSerializer

from materials.models import Course, Lesson
from materials.serializers import CourseSerializer, LessonSerializer
from users.permissions import IsModer, IsOwner


class CourseViewSet(viewsets.ModelViewSet[Course]):
    """ViewSet для CRUD-операций над курсами с разграничением прав доступа."""

    queryset = Course.objects.all()
    serializer_class = CourseSerializer

    def get_queryset(self) -> QuerySet[Course]:
        """Возвращает все курсы для модераторов и только собственные курсы для остальных пользователей."""
        user = self.request.user
        if not user.is_authenticated:
            return Course.objects.none()
        if user.groups.filter(name="moderators").exists():
            return Course.objects.all()
        return Course.objects.filter(owner=user)

    def perform_create(self, serializer: BaseSerializer[Course]) -> None:
        """Привязывает создаваемый курс к текущему авторизованному пользователю."""
        serializer.save(owner=self.request.user)

    def get_permissions(self) -> list[Any]:
        """Настраивает права доступа в зависимости от выполняемого действия (action)."""
        if self.action == "create":
            self.permission_classes = [IsAuthenticated, ~IsModer]
        elif self.action in ["update", "partial_update", "retrieve"]:
            self.permission_classes = [IsAuthenticated, IsModer | IsOwner]
        elif self.action == "destroy":
            self.permission_classes = [IsAuthenticated, ~IsModer, IsOwner]
        else:
            self.permission_classes = [IsAuthenticated]
        return [permission() for permission in self.permission_classes]


class LessonCreateAPIView(generics.CreateAPIView[Lesson]):
    """Generic-контроллер для создания нового урока (запрещено модераторам)."""

    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated, ~IsModer]

    def perform_create(self, serializer: BaseSerializer[Lesson]) -> None:
        """Привязывает создаваемый урок к текущему авторизованному пользователю."""
        serializer.save(owner=self.request.user)


class LessonListAPIView(generics.ListAPIView[Lesson]):
    """Generic-контроллер для получения списка уроков (все для модераторов, свои для владельцев)."""

    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self) -> QuerySet[Lesson]:
        """Возвращает все уроки для модераторов и только собственные уроки для остальных пользователей."""
        user = self.request.user
        if not user.is_authenticated:
            return Lesson.objects.none()
        if user.groups.filter(name="moderators").exists():
            return Lesson.objects.all()
        return Lesson.objects.filter(owner=user)


class LessonRetrieveAPIView(generics.RetrieveAPIView[Lesson]):
    """Generic-контроллер для просмотра одного урока (доступно модератору или владельцу)."""

    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated, IsModer | IsOwner]


class LessonUpdateAPIView(generics.UpdateAPIView[Lesson]):
    """Generic-контроллер для обновления урока (доступно модератору или владельцу)."""

    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated, IsModer | IsOwner]


class LessonDestroyAPIView(generics.DestroyAPIView[Lesson]):
    """Generic-контроллер для удаления урока (доступно только владельцу, не модератору)."""

    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated, ~IsModer, IsOwner]
