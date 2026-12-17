from typing import Protocol

from app.domain.entities.short_url import ShortUrl


class ShortUrlRepositoryProtocol(Protocol):
    """Протокол репозитория short URL."""

    async def add(self, short_url: ShortUrl) -> int:
        """
        Добавляет новую ссылку (short URL) в БД и возвращает присвоенный ей id.

        Транзакцию не коммитит, коммит выполняет Unit of Work.
        """
        ...

    async def get_by_id(self, short_url_id: int) -> ShortUrl | None:
        """Возвращает short URL по id или None, если такой записи нет."""
        ...

    async def get_max_id(self) -> int | None:
        """Возвращает максимальны id среди short URL или None, если записей нет."""
        ...
