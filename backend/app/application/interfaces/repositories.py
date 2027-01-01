from collections.abc import Mapping
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.domain.entities.refresh_session import RefreshSession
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

    async def get_by_id_for_update(self, user_id: int) -> User | None:
        """
        Возвращает пользователя по id или None и вешает жесткую блокировку (SELECT ... FOR UPDATE)
        на его запись до конца транзакции.

        Используется, когда пользователь читается для последующего изменения.
        """
        ...

    async def get_by_email(self, email: Email) -> User | None:
        """Возвращает пользователя по email или None."""
        ...

    async def update(self, user: User) -> None:
        """Сохраняет изменения пользователя. Транзакцию не коммитит."""
        ...


class RefreshSessionRepositoryProtocol(Protocol):
    """Протокол репозитория refresh-сессий."""

    async def add(self, session: RefreshSession) -> None:
        """Добавляет сессию."""
        ...

    async def get_by_id(self, session_id: UUID) -> RefreshSession | None:
        """Возвращает сессию по id или None."""
        ...

    async def rotate(
        self,
        session_id: UUID,
        old_jti: UUID,
        new_jti: UUID,
        used_at: datetime,
        expires_at: datetime,
    ) -> bool:
        """
        Заменяет jti сессии и продлевает ее, если текущий jti в БД равен old_jti.

        Возвращает False, если сессии нет или jti в БД и old_jti не совпадают.
        """
        ...

    async def delete(self, session_id: UUID) -> None:
        """Удаляет сессию."""
        ...

    async def delete_by_user_id(self, user_id: int) -> None:
        """Удаляет все сессии пользователя."""
        ...
