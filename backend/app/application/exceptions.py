from typing import final


class ApplicationError(Exception):
    """Базовый класс для всех исключений слоя приложения."""


@final
class ShortUrlNotFoundError(ApplicationError):
    """Вызывается, если short URL не найден."""
