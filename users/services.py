"""Сервисные функции для интеграции с платежной системой Stripe."""

from decimal import Decimal

import stripe
from django.conf import settings
from rest_framework.exceptions import APIException

stripe.api_key = settings.STRIPE_API_KEY


def create_stripe_product(name: str) -> str:
    """Создает продукт в Stripe и возвращает его идентификатор."""
    try:
        product = stripe.Product.create(name=name)
        return str(product.id)
    except stripe.error.StripeError as exc:
        raise APIException(detail=f"Ошибка Stripe при создании продукта: {exc.user_message or str(exc)}") from exc


def create_stripe_price(amount: Decimal, product_id: str) -> str:
    """Создает цену в Stripe (в копейках) для указанного продукта и возвращает ее ID."""
    try:
        price = stripe.Price.create(
            currency="rub",
            unit_amount=int(amount * 100),
            product=product_id,
        )
        return str(price.id)
    except stripe.error.StripeError as exc:
        raise APIException(detail=f"Ошибка Stripe при создании цены: {exc.user_message or str(exc)}") from exc


def create_stripe_session(price_id: str) -> tuple[str, str]:
    """Создает сессию оплаты в Stripe и возвращает кортеж (session_id, payment_url)."""
    try:
        session = stripe.checkout.Session.create(
            success_url="http://localhost:8000/",
            line_items=[{"price": price_id, "quantity": 1}],
            mode="payment",
        )
        return str(session.id), str(session.url)
    except stripe.error.StripeError as exc:
        raise APIException(detail=f"Ошибка Stripe при создании сессии: {exc.user_message or str(exc)}") from exc


def retrieve_stripe_session(session_id: str) -> dict[str, str]:
    """Получает статус сессии оплаты из Stripe по ее идентификатору."""
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        return {
            "session_id": str(session.id),
            "status": str(session.status),
            "payment_status": str(session.payment_status),
        }
    except stripe.error.StripeError as exc:
        raise APIException(
            detail=f"Ошибка Stripe при проверке статуса сессии: {exc.user_message or str(exc)}"
        ) from exc
