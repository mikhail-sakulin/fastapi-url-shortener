from typing import Protocol

from app.domain.entities.short_url import ShortUrl


class ShortUrlRepositoryProtocol(Protocol):
    """Протокол репозитория short URL."""

    async def add(self, short_url: ShortUrl) -> int:
        """
        Добавляет новую ссылку в БД и возвращает присвоенный ей id.

        Транзакцию не коммитит, коммит выполняет Unit of Work.
        """
        ...
