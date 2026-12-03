from dataclasses import dataclass
from typing import ClassVar, final
from urllib.parse import urlsplit

from app.domain.exceptions import InvalidOriginalUrlError


@final
@dataclass(frozen=True, slots=True)
class OriginalUrl:
    """
    Original URL, на который редиректит short URL. Разрешены только http/https.

    Поля класса:
        MAX_LENGTH: ClassVar[int] - максимальная длина original URL
        ALLOWED_SCHEMES: ClassVar[frozenset[str]] - разрешенные схемы URL (сетевые протоколы)

    Поля экземпляров:
        value: str - значение original URL
    """

    MAX_LENGTH: ClassVar[int] = 2048
    ALLOWED_SCHEMES: ClassVar[frozenset[str]] = frozenset({"http", "https"})

    value: str

    def __post_init__(self) -> None:
        if not self.value:
            raise InvalidOriginalUrlError("URL не может быть пустым")

        if len(self.value) > self.MAX_LENGTH:
            raise InvalidOriginalUrlError(
                f"Длина URL превышает максимум в {self.MAX_LENGTH} символов"
            )

        if any(char.isspace() for char in self.value):
            raise InvalidOriginalUrlError("URL не должен содержать пробельных символов")

        try:
            # urlsplit разбивает URL на 5 частей: схема, домен и порт, путь,
            # query-параметры и якорь
            parts = urlsplit(self.value)
        except ValueError as e:
            # from e сохраняет исходное исключение в трейсбеке
            raise InvalidOriginalUrlError("неверный формат URL") from e

        if parts.scheme not in self.ALLOWED_SCHEMES:
            allowed = ", ".join(sorted(self.ALLOWED_SCHEMES))
            raise InvalidOriginalUrlError(f"допускаются только схемы: {allowed}")

        if not parts.hostname:
            raise InvalidOriginalUrlError("URL должен содержать домен или хост")

    def __str__(self) -> str:
        return self.value
