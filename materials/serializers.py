"""Сериализаторы приложения materials для преобразования моделей в JSON."""

from rest_framework import serializers

from materials.models import Course, Lesson


class CourseSerializer(serializers.ModelSerializer[Course]):
    """Базовый сериализатор для модели курса."""

    class Meta:
        """Метаданные сериализатора курса."""

        model = Course
        fields = "__all__"


class LessonSerializer(serializers.ModelSerializer[Lesson]):
    """Базовый сериализатор для модели урока."""

    class Meta:
        """Метаданные сериализатора урока."""

        model = Lesson
        fields = "__all__"
