from typing import final


class ApplicationError(Exception):
    """Базовый класс для всех исключений слоя приложения."""


@final
class ShortUrlNotFoundError(ApplicationError):
    """Вызывается, если short URL не найден."""


@final
class EmailAlreadyExistsError(ApplicationError):
    """Вызывается, если email уже занят другим неудаленным пользователем."""
