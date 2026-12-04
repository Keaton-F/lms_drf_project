"""Контроллеры приложения materials (ViewSet для курсов, Generics для уроков и APIView для подписок)."""

from typing import Any

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import generics, serializers, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.views import APIView

from materials.models import Course, Lesson, Subscription
from materials.paginators import MaterialsPagination
from materials.serializers import CourseSerializer, LessonSerializer
from users.models import User
from users.permissions import IsModer, IsOwner


class CourseViewSet(viewsets.ModelViewSet[Course]):
    """ViewSet для CRUD-операций над курсами с разграничением прав доступа и пагинацией."""

    queryset = Course.objects.all().order_by("id")
    serializer_class = CourseSerializer
    pagination_class = MaterialsPagination

    def get_queryset(self) -> QuerySet[Course]:
        """Возвращает все курсы для модераторов и только собственные курсы для остальных пользователей."""
        user = self.request.user
        if not user.is_authenticated:
            return Course.objects.none()
        if user.groups.filter(name="moderators").exists():
            return Course.objects.all().order_by("id")
        return Course.objects.filter(owner=user).order_by("id")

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
    """Generic-контроллер для получения списка уроков с пагинацией."""

    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = MaterialsPagination

    def get_queryset(self) -> QuerySet[Lesson]:
        """Возвращает все уроки для модераторов и только собственные уроки для остальных пользователей."""
        user = self.request.user
        if not user.is_authenticated:
            return Lesson.objects.none()
        if user.groups.filter(name="moderators").exists():
            return Lesson.objects.all().order_by("id")
        return Lesson.objects.filter(owner=user).order_by("id")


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


class SubscriptionAPIView(APIView):
    """Контроллер для установки и удаления подписки пользователя на обновления курса."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Управление подпиской на курс",
        description="Добавляет подписку текущего пользователя на курс при ее отсутствии или удаляет при наличии.",
        request=inline_serializer(
            name="SubscriptionRequest",
            fields={"course_id": serializers.IntegerField(help_text="ID курса для подписки/отписки")},
        ),
        responses={
            200: inline_serializer(
                name="SubscriptionResponse",
                fields={"message": serializers.CharField()},
            ),
            404: OpenApiResponse(description="Курс с указанным ID не найден"),
        },
    )
    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Добавляет подписку при ее отсутствии или удаляет при наличии."""
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)

        course_id = request.data.get("course_id") if isinstance(request.data, dict) else None
        course_item = get_object_or_404(Course, pk=course_id)

        subs_item = Subscription.objects.filter(user=user, course=course_item)

        if subs_item.exists():
            subs_item.delete()
            message = "подписка удалена"
        else:
            Subscription.objects.create(user=user, course=course_item)
            message = "подписка добавлена"

        return Response({"message": message}, status=status.HTTP_200_OK)
