from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime
from types import TracebackType
from typing import Self

from app.domain.entities.short_url import ShortUrl
from app.domain.value_objects.original_url import OriginalUrl


class FakeShortUrlRepository:
    """
    Fake репозиторий short URL, сохраняющий объекты в ОП, реализует ShortUrlRepositoryProtocol.

    Поля экземпляров:
        committed: dict[int, ShortUrl] - записи, закоммиченные транзакцией
        _pending: dict[int, ShortUrl] - записи текущей незакоммиченной транзакции
        _next_id: int - следующий id
    """

    def __init__(self, first_id: int) -> None:
        self.committed: dict[int, ShortUrl] = {}
        self._pending: dict[int, ShortUrl] = {}
        self._next_id = first_id

    async def add(self, short_url: ShortUrl) -> int:
        """Присваивает id и кладет запись в репозиторий."""
        new_id = self._next_id
        self._next_id += 1
        # ShortUrl неизменяем, создается копия с нужным id.
        self._pending[new_id] = replace(short_url, id=new_id)
        return new_id

    async def get_by_id(self, short_url_id: int) -> ShortUrl | None:
        """Возвращает запись по id."""
        if short_url_id in self._pending:
            return self._pending[short_url_id]
        return self.committed.get(short_url_id)

    def commit(self) -> None:
        """Фиксирует записи текущей транзакции."""
        self.committed.update(self._pending)
        self._pending.clear()

    def rollback(self) -> None:
        """Откатывает записи текущей транзакции."""
        self._pending.clear()

    async def get_max_id(self) -> int | None:
        """
        Возвращает максимальный id среди закоммиченных записей и записей из текущей транзакции.
        """
        ids = [*self.committed, *self._pending]
        return max(ids) if ids else None

    async def add_clicks(self, deltas: Mapping[int, int], accessed_at: datetime) -> None:
        for short_url_id, delta in deltas.items():
            storage = self._pending if short_url_id in self._pending else self.committed
            short_url = storage.get(short_url_id)
            if short_url is None:
                continue

            storage[short_url_id] = replace(
                short_url, clicks_count=short_url.clicks_count + delta, last_accessed_at=accessed_at
            )


class FakeUnitOfWork:
    """
    Fake Unit of Work, реализует UnitOfWorkProtocol.

    Поля экземпляров:
        short_urls: FakeShortUrlRepository - репозиторий FakeShortUrlRepository
        _entered_count: int - число входов в блок async with
        _in_context: bool - находится ли выполнение внутри блока async with
    """

    def __init__(self, first_id: int = 1) -> None:
        self.short_urls = FakeShortUrlRepository(first_id)
        self._entered_count = 0
        self._in_context = False

    @property
    def entered_count(self) -> int:
        """Возвращает количество входов в блок async with."""
        return self._entered_count

    async def __aenter__(self) -> Self:
        self._entered_count += 1
        self._in_context = True
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self._in_context = False
        self.short_urls.rollback()

    async def commit(self) -> None:
        if not self._in_context:
            raise RuntimeError("commit() можно вызывать только внутри блока async with")
        self.short_urls.commit()


class FakeShortUrlCache:
    """
    Fake кеша short URL в ОП, реализует ShortUrlCacheProtocol.

    Поля экземпляров:
        storage: dict[int, OriginalUrl] - содержимое кеша, id -> original URL
    """

    def __init__(self) -> None:
        self.storage: dict[int, OriginalUrl] = {}

    async def get_original_url(self, short_url_id: int) -> OriginalUrl | None:
        return self.storage.get(short_url_id)

    async def set_original_url(self, short_url_id: int, original_url: OriginalUrl) -> None:
        self.storage[short_url_id] = original_url


class FakeClickCounter:
    """
    Fake счетчика переходов по hort URL в ОП, реализует ClickCounterProtocol.

    Поля экземпляров:
        clicks: dict[int, int] - id short URL -> число кликов
    """

    def __init__(self) -> None:
        self.clicks: dict[int, int] = {}

    async def increment(self, short_url_id: int) -> None:
        self.clicks[short_url_id] = self.clicks.get(short_url_id, 0) + 1


class FakePendingClicksStore:
    """
    Fake хранилища накопленных кликов в ОП, реализует PendingClicksStoreProtocol.

    Поля экземпляров:
        pending: dict[int, int] - накопленные клики, id short URL -> число кликов
        taken: dict[int, int] | None - клики, выданные take_pending_clicks и еще не очищенные
    """

    def __init__(self) -> None:
        self.pending: dict[int, int] = {}
        self.taken: dict[int, int] | None = None

    async def take_pending_clicks(self) -> dict[int, int]:
        # Если клики, выданные ранее take_pending_clicks, (taken) не очищены, то возвращаются они.
        if self.taken is not None:
            # Копия словаря
            return dict(self.taken)

        if not self.pending:
            return {}

        self.taken = self.pending
        self.pending = {}

        return dict(self.taken)

    async def clear_taken_clicks(self) -> None:
        self.taken = None
