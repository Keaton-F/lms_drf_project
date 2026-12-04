"""Автотесты для приложения users (регистрация, профили пользователей и платежи)."""

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from materials.models import Course
from users.models import Payment, User


class UserAndPaymentTestCase(APITestCase):
    """Набор тестов для проверки регистрации, CRUD пользователей, прав на профиль и списка платежей."""

    def setUp(self) -> None:
        """Создает двух пользователей, курс и платеж."""
        self.user1 = User.objects.create(email="u1@sky.pro", first_name="Иван", last_name="Иванов")
        self.user2 = User.objects.create(email="u2@sky.pro", first_name="Петр", last_name="Петров")
        self.course = Course.objects.create(title="Курс", owner=self.user1)
        self.payment = Payment.objects.create(
            user=self.user1,
            paid_course=self.course,
            amount=10000.00,
            payment_method=Payment.PAYMENT_CASH,
        )

    def test_user_registration(self) -> None:
        """Проверяет регистрацию нового пользователя без аутентификации."""
        url = reverse("users:register")
        data = {"email": "new@sky.pro", "password": "SuperSecretPassword123"}
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email="new@sky.pro").exists())

    def test_user_profile_visibility_and_permissions(self) -> None:
        """Проверяет разграничение данных своего и чужого профиля и запрет чужого редактирования."""
        self.client.force_authenticate(user=self.user1)

        # Свой профиль: видны фамилия и платежи
        own_url = reverse("users:user-detail", args=[self.user1.pk])
        own_res = self.client.get(own_url)
        self.assertEqual(own_res.status_code, status.HTTP_200_OK)
        self.assertIn("last_name", own_res.data)
        self.assertIn("payments", own_res.data)

        # Чужой профиль: скрыты фамилия и платежи
        other_url = reverse("users:user-detail", args=[self.user2.pk])
        other_res = self.client.get(other_url)
        self.assertEqual(other_res.status_code, status.HTTP_200_OK)
        self.assertNotIn("last_name", other_res.data)
        self.assertNotIn("payments", other_res.data)

        # Запрет редактирования чужого профиля
        update_other_url = reverse("users:user-update", args=[self.user2.pk])
        self.assertEqual(
            self.client.patch(update_other_url, {"city": "Москва"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Разрешение редактирования и удаления своего профиля
        update_own_url = reverse("users:user-update", args=[self.user1.pk])
        self.assertEqual(
            self.client.patch(update_own_url, {"city": "Казань"}, format="json").status_code, status.HTTP_200_OK
        )

        delete_own_url = reverse("users:user-delete", args=[self.user1.pk])
        self.assertEqual(self.client.delete(delete_own_url).status_code, status.HTTP_204_NO_CONTENT)

    def test_payment_list_filtering(self) -> None:
        """Проверяет вывод и фильтрацию списка платежей."""
        self.client.force_authenticate(user=self.user1)
        url = reverse("users:payment-list")
        response = self.client.get(url, {"payment_method": "cash"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
