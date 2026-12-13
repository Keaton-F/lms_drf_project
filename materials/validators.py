"""Кастомные валидаторы приложения materials."""

from typing import Any
from urllib.parse import urlparse

from rest_framework.serializers import ValidationError


class YoutubeOnlyValidator:
    """Проверяет, что переданная ссылка ведет исключительно на домен youtube.com."""

    def __init__(self, field: str) -> None:
        """Инициализирует валидатор с указанием имени проверяемого поля."""
        self.field = field

    def __call__(self, value: dict[str, Any]) -> None:
        """Проверяет URL в указанном поле и выбрасывает ValidationError при нарушении."""
        url = value.get(self.field)
        if not url:
            return

        parsed_url = urlparse(str(url))
        domain = parsed_url.netloc.lower()

        if domain not in ("youtube.com", "www.youtube.com"):
            raise ValidationError({self.field: "Допускаются только ссылки на ресурс youtube.com."})
