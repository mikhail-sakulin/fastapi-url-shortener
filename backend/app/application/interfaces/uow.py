from types import TracebackType
from typing import Protocol, Self

from app.application.interfaces.repositories import ShortUrlRepositoryProtocol


class UnitOfWorkProtocol(Protocol):
    """
    Протокол Unit of Work. Объединяет репозитории в рамках одной транзакции в БД.

    Поля экземпляров:
        short_urls: ShortUrlRepositoryProtocol - репозиторий short URL
    """

    short_urls: ShortUrlRepositoryProtocol

    async def __aenter__(self) -> Self:
        """Открывает транзакцию в БД."""
        ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Выполняет rollback при наличии незакоммиченных изменений и закрывает сессию БД."""
        ...

    async def commit(self) -> None:
        """Фиксирует транзакцию."""
        ...
