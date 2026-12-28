from collections.abc import Mapping
from datetime import datetime
from typing import Protocol

from app.domain.entities.short_url import ShortUrl
from app.domain.entities.user import User
from app.domain.value_objects.email import Email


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
        """Возвращает максимальный id среди short URL или None, если записей нет."""
        ...

    async def add_clicks(self, deltas: Mapping[int, int], accessed_at: datetime) -> None:
        """Прибавляет число переходов по short URL к числу в БД и задает last_accessed_at."""
        ...


class UserRepositoryProtocol(Protocol):
    """Протокол репозитория пользователей."""

    async def add(self, user: User) -> int:
        """
        Добавляет пользователя и возвращает его id.

        Транзакцию не коммитит, коммит выполняет Unit of Work.

        Raises:
            EmailAlreadyExistsError: если email уже занят.
        """
        ...

    async def get_by_id(self, user_id: int) -> User | None:
        """Возвращает пользователя по id или None."""
        ...

    async def get_by_email(self, email: Email) -> User | None:
        """Возвращает пользователя по email или None."""
        ...
