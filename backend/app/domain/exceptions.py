from typing import final


class DomainError(Exception):
    """Базовый класс для всех доменных исключений."""


@final
class InvalidOriginalUrlError(DomainError):
    """Вызывается при невалидном original URL."""


@final
class InvalidSlugError(DomainError):
    """Вызывается при невалидном slug."""


@final
class IdOutOfRangeError(DomainError):
    """Вызывается, если id short URL выходит за допустимый диапазон кодирования Фейстеля."""


@final
class InvalidEmailError(DomainError):
    """Вызывается при невалидном email."""


@final
class InvalidUsernameError(DomainError):
    """Вызывается при невалидном username."""


@final
class InvalidPasswordError(DomainError):
    """Вызывается при невалидном password."""
