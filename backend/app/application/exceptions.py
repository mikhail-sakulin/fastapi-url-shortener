from typing import final


class ApplicationError(Exception):
    """Базовый класс для всех исключений слоя приложения."""


@final
class ShortUrlNotFoundError(ApplicationError):
    """Вызывается, если short URL не найден."""


@final
class EmailAlreadyExistsError(ApplicationError):
    """Вызывается, если email уже занят другим неудаленным пользователем."""


@final
class InvalidTokenError(ApplicationError):
    """Вызывается, если токен поддельный, поврежден, просрочен или не того типа."""


@final
class InvalidCredentialsError(ApplicationError):
    """Вызывается при неверном email или пароле."""


@final
class UserNotFoundError(ApplicationError):
    """Вызывается, если пользователь не найден или удален."""


@final
class InvalidCurrentPasswordError(ApplicationError):
    """Вызывается, если при смене пароля неверно указан текущий пароль."""
