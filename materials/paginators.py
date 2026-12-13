"""Классы пагинации приложения materials."""

from rest_framework.pagination import PageNumberPagination


class MaterialsPagination(PageNumberPagination):
    """Пагинатор для вывода списков курсов и уроков."""

    page_size = 5
    page_size_query_param = "page_size"
    max_page_size = 50
