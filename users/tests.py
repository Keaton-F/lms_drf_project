"""Автотесты для приложения users (регистрация, профили пользователей и платежи)."""

from typing import Any
from unittest.mock import patch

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

    @patch("users.views.create_stripe_session", return_value=("cs_test_123", "https://stripe.com"))
    @patch("users.views.create_stripe_price", return_value="price_test_123")
    @patch("users.views.create_stripe_product", return_value="prod_test_123")
    @patch(
        "users.views.retrieve_stripe_session",
        return_value={"session_id": "cs_test_123", "status": "complete", "payment_status": "paid"},
    )
    def test_stripe_payment_create_and_status(
        self,
        mock_retrieve: Any,
        mock_product: Any,
        mock_price: Any,
        mock_session: Any,
    ) -> None:
        """Проверяет создание платежа через Stripe и синхронизацию статуса сессии."""
        self.client.force_authenticate(user=self.user1)
        create_url = reverse("users:payment-create")
        data = {"paid_course": self.course.pk, "amount": "5000.00", "payment_method": Payment.PAYMENT_TRANSFER}
        res = self.client.post(create_url, data, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["session_id"], "cs_test_123")
        self.assertEqual(res.data["payment_link"], "https://stripe.com")

        status_url = reverse("users:payment-status", args=[res.data["id"]])
        status_res = self.client.get(status_url)
        self.assertEqual(status_res.status_code, status.HTTP_200_OK)
        self.assertEqual(status_res.data["payment_status"], "paid")

    def test_deactivate_inactive_users_task(self) -> None:
        """Проверяет блокировку пользователей, не заходивших более 30 дней."""
        from datetime import timedelta

        from django.utils import timezone

        from users.tasks import deactivate_inactive_users

        self.user1.last_login = timezone.now() - timedelta(days=35)
        self.user1.save(update_fields=["last_login"])

        self.user2.last_login = timezone.now() - timedelta(days=5)
        self.user2.save(update_fields=["last_login"])

        deactivated_count = deactivate_inactive_users()
        self.assertEqual(deactivated_count, 1)

        self.user1.refresh_from_db()
        self.user2.refresh_from_db()
        self.assertFalse(self.user1.is_active)
        self.assertTrue(self.user2.is_active)
