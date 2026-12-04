"""Сериализаторы приложения materials для преобразования моделей в JSON."""

from rest_framework import serializers

from materials.models import Course, Lesson, Subscription
from materials.validators import YoutubeOnlyValidator


class LessonSerializer(serializers.ModelSerializer[Lesson]):
    """Сериализатор для модели урока с валидацией ссылки на видео."""

    class Meta:
        """Метаданные сериализатора урока."""

        model = Lesson
        fields = "__all__"
        validators = [YoutubeOnlyValidator(field="video_url")]


class CourseSerializer(serializers.ModelSerializer[Course]):
    """Сериализатор для модели курса с подсчетом уроков, их списком и признаком подписки."""

    lessons_count = serializers.SerializerMethodField()
    lessons = LessonSerializer(many=True, read_only=True)
    is_subscribed = serializers.SerializerMethodField()

    class Meta:
        """Метаданные сериализатора курса."""

        model = Course
        fields = ("id", "title", "preview", "description", "owner", "lessons_count", "lessons", "is_subscribed")

    def get_lessons_count(self, obj: Course) -> int:
        """Возвращает общее количество уроков в данном курсе."""
        return obj.lessons.count()

    def get_is_subscribed(self, obj: Course) -> bool:
        """Проверяет, подписан ли текущий пользователь на обновления курса."""
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return Subscription.objects.filter(user=request.user, course=obj).exists()
        return False
