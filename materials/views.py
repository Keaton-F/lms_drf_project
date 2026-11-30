"""Контроллеры приложения materials (ViewSet для курсов и Generics для уроков)."""

from rest_framework import generics, viewsets

from materials.models import Course, Lesson
from materials.serializers import CourseSerializer, LessonSerializer


class CourseViewSet(viewsets.ModelViewSet[Course]):
    """ViewSet для полного набора CRUD-операций над курсами."""

    queryset = Course.objects.all()
    serializer_class = CourseSerializer


class LessonCreateAPIView(generics.CreateAPIView[Lesson]):
    """Generic-контроллер для создания нового урока."""

    serializer_class = LessonSerializer


class LessonListAPIView(generics.ListAPIView[Lesson]):
    """Generic-контроллер для получения списка всех уроков."""

    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer


class LessonRetrieveAPIView(generics.RetrieveAPIView[Lesson]):
    """Generic-контроллер для получения детальной информации об одном уроке."""

    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer


class LessonUpdateAPIView(generics.UpdateAPIView[Lesson]):
    """Generic-контроллер для обновления существующего урока."""

    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer


class LessonDestroyAPIView(generics.DestroyAPIView[Lesson]):
    """Generic-контроллер для удаления урока."""

    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
