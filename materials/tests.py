"""Автотесты для приложения materials (уроки, курсы, подписки, валидация, пагинация и права доступа)."""

from typing import Any
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from materials.models import Course, Lesson, Subscription
from users.models import User


class LessonAndSubscriptionTestCase(APITestCase):
    """Набор тестов для проверки CRUD уроков, валидатора ссылок, прав доступа и подписок на курсы."""

    def setUp(self) -> None:
        """Подготавливает тестовых пользователей (владелец, другой пользователь, модератор), курс и урок."""
        self.owner = User.objects.create(email="owner@sky.pro")
        self.other_user = User.objects.create(email="other@sky.pro")
        self.moderator = User.objects.create(email="moder@sky.pro")

        moder_group, _ = Group.objects.get_or_create(name="moderators")
        self.moderator.groups.add(moder_group)

        self.course = Course.objects.create(
            title="Тестовый курс",
            description="Описание курса",
            owner=self.owner,
        )
        self.lesson = Lesson.objects.create(
            title="Тестовый урок",
            description="Описание урока",
            video_url="https://youtube.com",
            course=self.course,
            owner=self.owner,
        )

    def test_lesson_create_success(self) -> None:
        """Проверяет успешное создание урока владельцем со ссылкой на youtube.com."""
        self.client.force_authenticate(user=self.owner)
        url = reverse("materials:lesson-create")
        data = {
            "title": "Новый урок",
            "description": "Текст",
            "video_url": "https://youtube.com",
            "course": self.course.pk,
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Lesson.objects.count(), 2)
        self.assertEqual(response.data["owner"], self.owner.pk)

    def test_lesson_create_invalid_video_url(self) -> None:
        """Проверяет отклонение ссылки на сторонний ресурс (не youtube.com)."""
        self.client.force_authenticate(user=self.owner)
        url = reverse("materials:lesson-create")
        data = {
            "title": "Урок с плохой ссылкой",
            "video_url": "https://rutube.ru",
            "course": self.course.pk,
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("video_url", response.data)

    def test_lesson_create_forbidden_for_moderator(self) -> None:
        """Проверяет запрет создания урока для модератора."""
        self.client.force_authenticate(user=self.moderator)
        url = reverse("materials:lesson-create")
        data = {"title": "Урок от модератора", "course": self.course.pk}
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_lesson_list_and_pagination(self) -> None:
        """Проверяет вывод списка уроков с пагинацией и фильтрацией по владельцу."""
        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.owner)
        url = reverse("materials:lesson-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(len(response.data["results"]), 1)

        # Другой пользователь не видит чужие уроки
        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.other_user)
        response_other = self.client.get(url)
        self.assertEqual(response_other.data["count"], 0)

        # Модератор видит все уроки
        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.moderator)
        response_moder = self.client.get(url)
        self.assertEqual(response_moder.data["count"], 1)

    def test_lesson_retrieve_permissions(self) -> None:
        """Проверяет просмотр одного урока для владельца, модератора и постороннего пользователя."""
        url = reverse("materials:lesson-get", args=[self.lesson.pk])

        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.moderator)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_403_FORBIDDEN)

    def test_lesson_update_permissions(self) -> None:
        """Проверяет обновление урока для владельца, модератора и постороннего пользователя."""
        url = reverse("materials:lesson-update", args=[self.lesson.pk])

        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.owner)
        response = self.client.patch(url, {"title": "Обновлено владельцем"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.moderator)
        response_moder = self.client.patch(url, {"title": "Обновлено модератором"}, format="json")
        self.assertEqual(response_moder.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.other_user)
        response_other = self.client.patch(url, {"title": "Взлом"}, format="json")
        self.assertEqual(response_other.status_code, status.HTTP_403_FORBIDDEN)

    def test_lesson_delete_permissions(self) -> None:
        """Проверяет удаление урока: запрещено модератору и чужому пользователю, разрешено владельцу."""
        url = reverse("materials:lesson-delete", args=[self.lesson.pk])

        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.moderator)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Lesson.objects.count(), 0)

    def test_subscription_toggle_and_course_flag(self) -> None:
        """Проверяет добавление и удаление подписки на курс и отображение флага is_subscribed."""
        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.other_user)
        sub_url = reverse("materials:subscription-toggle")
        course_url = reverse("materials:courses-list")

        # 1. Добавляем подписку
        response_add = self.client.post(sub_url, {"course_id": self.course.pk}, format="json")
        self.assertEqual(response_add.status_code, status.HTTP_200_OK)
        self.assertEqual(response_add.data["message"], "подписка добавлена")
        self.assertTrue(Subscription.objects.filter(user=self.other_user, course=self.course).exists())

        # Проверяем признак is_subscribed=True у владельца после подписки
        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.owner)
        self.client.post(sub_url, {"course_id": self.course.pk}, format="json")
        course_response = self.client.get(course_url)
        self.assertTrue(course_response.data["results"][0]["is_subscribed"])

        # 2. Удаляем подписку повторным запросом
        response_del = self.client.post(sub_url, {"course_id": self.course.pk}, format="json")
        self.assertEqual(response_del.status_code, status.HTTP_200_OK)
        self.assertEqual(response_del.data["message"], "подписка удалена")
        self.assertFalse(Subscription.objects.filter(user=self.owner, course=self.course).exists())

        # 3. Ошибка при передаче несуществующего курса
        response_404 = self.client.post(sub_url, {"course_id": 99999}, format="json")
        self.assertEqual(response_404.status_code, status.HTTP_404_NOT_FOUND)

    def test_course_crud_permissions(self) -> None:
        """Проверяет CRUD курсов для владельца, модератора и другого пользователя (доп. задание)."""
        list_url = reverse("materials:courses-list")
        detail_url = reverse("materials:courses-detail", args=[self.course.pk])

        # Создание курса владельцем
        self.client.force_authenticate(user=self.owner)
        res_create = self.client.post(list_url, {"title": "Курс 2"}, format="json")
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)

        # Модератор не может создать и удалить, но может обновить
        self.client.force_authenticate(user=self.moderator)
        self.assertEqual(
            self.client.post(list_url, {"title": "Курс 3"}, format="json").status_code, status.HTTP_403_FORBIDDEN
        )
        self.assertEqual(
            self.client.patch(detail_url, {"title": "Правка модера"}, format="json").status_code, status.HTTP_200_OK
        )
        self.assertEqual(self.client.delete(detail_url).status_code, status.HTTP_403_FORBIDDEN)

        # Владелец может удалить свой курс
        self.client.force_authenticate(user=None)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.delete(detail_url).status_code, status.HTTP_204_NO_CONTENT)

    @patch("materials.views.send_course_update_email.delay")
    def test_course_update_sends_email_after_4_hours(self, mock_delay: Any) -> None:
        """Проверяет запуск задачи рассылки только если курс не обновлялся более 4 часов."""
        from datetime import timedelta

        from django.utils import timezone

        self.client.force_authenticate(user=self.owner)
        detail_url = reverse("materials:courses-detail", args=[self.course.pk])

        # Курс только что создан (< 4 часов) — рассылка не запускается
        self.client.patch(detail_url, {"title": "Быстрое обновление"}, format="json")
        mock_delay.assert_not_called()

        # Сдвигаем updated_at на 5 часов назад (> 4 часов) — рассылка запускается
        Course.objects.filter(pk=self.course.pk).update(updated_at=timezone.now() - timedelta(hours=5))
        self.client.patch(detail_url, {"title": "Обновление через 5 часов"}, format="json")
        mock_delay.assert_called_once_with(self.course.pk)
