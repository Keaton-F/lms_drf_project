"""Сериализаторы приложения materials для преобразования моделей в JSON."""

from rest_framework import serializers

from materials.models import Course, Lesson


class LessonSerializer(serializers.ModelSerializer[Lesson]):
    """Базовый сериализатор для модели урока."""

    class Meta:
        """Метаданные сериализатора урока."""

        model = Lesson
        fields = "__all__"


class CourseSerializer(serializers.ModelSerializer[Course]):
    """Сериализатор для модели курса с подсчетом и выводом связанных уроков."""

    lessons_count = serializers.SerializerMethodField()
    lessons = LessonSerializer(many=True, read_only=True)

    class Meta:
        """Метаданные сериализатора курса."""

        model = Course
        fields = ("id", "title", "preview", "description", "lessons_count", "lessons")

    def get_lessons_count(self, obj: Course) -> int:
        """Возвращает общее количество уроков в данном курсе."""
        return obj.lessons.count()
