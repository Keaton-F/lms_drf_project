"""Модели приложения materials для управления курсами, уроками и подписками."""

from django.conf import settings
from django.db import models


class Course(models.Model):
    """Модель учебного курса."""

    title = models.CharField(max_length=150, verbose_name="Название")
    preview = models.ImageField(upload_to="materials/courses/", blank=True, null=True, verbose_name="Превью")
    description = models.TextField(blank=True, null=True, verbose_name="Описание")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="courses",
        verbose_name="Владелец",
    )
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата последнего обновления")

    class Meta:
        """Метаданные модели курса."""

        verbose_name = "Курс"
        verbose_name_plural = "Курсы"

    def __str__(self) -> str:
        """Возвращает строковое представление курса (его название)."""
        return self.title


class Lesson(models.Model):
    """Модель учебного урока, привязанного к конкретному курсу."""

    title = models.CharField(max_length=150, verbose_name="Название")
    description = models.TextField(blank=True, null=True, verbose_name="Описание")
    preview = models.ImageField(upload_to="materials/lessons/", blank=True, null=True, verbose_name="Превью")
    video_url = models.URLField(blank=True, null=True, verbose_name="Ссылка на видео")
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="lessons",
        verbose_name="Курс",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="lessons",
        verbose_name="Владелец",
    )

    class Meta:
        """Метаданные модели урока."""

        verbose_name = "Урок"
        verbose_name_plural = "Уроки"

    def __str__(self) -> str:
        """Возвращает строковое представление урока (его название)."""
        return self.title


class Subscription(models.Model):
    """Модель подписки пользователя на обновления курса."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscriptions",
        verbose_name="Пользователь",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="subscriptions",
        verbose_name="Курс",
    )

    class Meta:
        """Метаданные модели подписки."""

        verbose_name = "Подписка"
        verbose_name_plural = "Подписки"
        constraints = [models.UniqueConstraint(fields=["user", "course"], name="unique_user_course_subscription")]

    def __str__(self) -> str:
        """Возвращает строковое представление подписки."""
        return f"Подписка {self.user} на {self.course}"
