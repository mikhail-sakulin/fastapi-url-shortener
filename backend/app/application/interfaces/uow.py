from types import TracebackType
from typing import Protocol, Self

from app.application.interfaces.repositories import (
    RefreshSessionRepositoryProtocol,
    ShortUrlRepositoryProtocol,
    UserRepositoryProtocol,
)


class UnitOfWorkProtocol(Protocol):
    """
    Протокол Unit of Work. Объединяет репозитории в рамках одной транзакции в БД.

    Свойства экземпляров:
        short_urls: ShortUrlRepositoryProtocol - репозиторий short URL
    """

    # short_urls объявлено как @property без сеттера: протокол разрешает только чтение (извне).
    #
    # При указании "short_urls: ShortUrlRepositoryProtocol" вместо @property будет считаться,
    # что поле можно и читать, и изменять. Тогда mypy будет требовать строгого совпадения типов:
    # в протоколе и реализации. В реализации тип поля short_urls не получится указать как
    # FakeShortUrlRepository для тестирования.
    #
    # При замене на свойство @property без сеттера задается только чтение (извне), запись
    # невозможна. Тогда тип поля в реализации не обязан быть строго ShortUrlRepositoryProtocol и
    # FakeShortUrlRepository допустим.
    @property
    def short_urls(self) -> ShortUrlRepositoryProtocol: ...

    @property
    def users(self) -> UserRepositoryProtocol: ...

    @property
    def refresh_sessions(self) -> RefreshSessionRepositoryProtocol: ...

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
