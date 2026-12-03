import re
from dataclasses import dataclass
from typing import ClassVar, final

from app.domain.exceptions import InvalidSlugError


@final
@dataclass(frozen=True, slots=True)
class Slug:
    """
    Slug для short URL.

    Представляет собой строку из 6 символов в Base62, которая формируется
    путем кодирования ID short URL.

    Поля класса:
        LENGTH: ClassVar[int] - длина slug
        _PATTERN: ClassVar[re.Pattern[str]] - регулярное выражение для валидации slug

    Поля экземпляров:
        value: str - значение slug
    """

    LENGTH: ClassVar[int] = 6
    # {{ }} - для re, { } - для f-строки
    _PATTERN: ClassVar[re.Pattern[str]] = re.compile(rf"[0-9a-zA-Z]{{{LENGTH}}}")

    value: str

    def __post_init__(self) -> None:
        if not self._PATTERN.fullmatch(self.value):
            raise InvalidSlugError("неверный формат slug")

    def __str__(self) -> str:
        return self.value
