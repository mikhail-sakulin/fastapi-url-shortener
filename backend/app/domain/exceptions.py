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
