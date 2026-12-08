"""Периодические и фоновые задачи Celery для приложения users."""

from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from users.models import User


@shared_task
def deactivate_inactive_users() -> int:
    """Блокирует активных пользователей, которые не заходили на платформу более 30 дней."""
    month_ago = timezone.now() - timedelta(days=30)
    inactive_users = User.objects.filter(is_active=True, last_login__lt=month_ago)
    updated_count: int = inactive_users.update(is_active=False)
    return updated_count
