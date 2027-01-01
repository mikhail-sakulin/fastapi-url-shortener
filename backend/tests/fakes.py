from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime
from types import TracebackType
from typing import Final, Self
from uuid import UUID

from app.application.exceptions import EmailAlreadyExistsError, InvalidTokenError
from app.application.interfaces.token_service import RefreshTokenPayload
from app.domain.entities.refresh_session import RefreshSession
from app.domain.entities.short_url import ShortUrl
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.original_url import OriginalUrl


# Распространенные пароли, которые подходят по формату, но не проходят валидацию
BLOCKED_PASSWORDS: Final[list[str]] = ["password123", "qwerty123"]
DUMMY_PASSWORD_HASH: Final[str] = "hashed:dummy-password"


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
        # Используется replace - создается новый объект-датакласс, чтобы объект не
        # менялся в fake репозитории, в настоящем репозитории новый объект создается каждый раз
        # через функцию-маппер to_entity().
        short_url = self._pending.get(short_url_id) or self.committed.get(short_url_id)
        if short_url is None:
            return None

        return replace(short_url)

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
        self.users = FakeUserRepository()
        self.refresh_sessions = FakeRefreshSessionRepository()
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
        self.users.rollback()
        self.refresh_sessions.rollback()

    async def commit(self) -> None:
        if not self._in_context:
            raise RuntimeError("commit() можно вызывать только внутри блока async with")
        self.short_urls.commit()
        self.users.commit()
        self.refresh_sessions.commit()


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


class FakeUserRepository:
    """
    Fake репозиторий пользователей в ОП, реализует UserRepositoryProtocol.

    Поля экземпляров:
        committed: dict[int, ShortUrl] - записи, закоммиченные транзакцией
        _pending: dict[int, ShortUrl] - записи текущей незакоммиченной транзакции
        _next_id: int - следующий id
    """

    def __init__(self) -> None:
        self.committed: dict[int, User] = {}
        self._pending: dict[int, User] = {}
        self._next_id = 1

    async def add(self, user: User) -> int:
        # Имитация частичного уникального индекса
        if await self.get_by_email(user.email) is not None:
            raise EmailAlreadyExistsError("Email уже занят")

        new_id = self._next_id
        self._next_id += 1
        self._pending[new_id] = replace(user, id=new_id)
        return new_id

    async def get_by_id(self, user_id: int) -> User | None:
        user = self._pending.get(user_id) or self.committed.get(user_id)
        if user is None or user.is_deleted:
            return None
        return replace(user)

    async def get_by_id_for_update(self, user_id: int) -> User | None:
        # Блокировки в fake нет, так как конкурентных транзакций нет
        return await self.get_by_id(user_id)

    async def get_by_email(self, email: Email) -> User | None:
        # Версии объектов из транзакции перекрывают закоммиченные
        for user in {**self.committed, **self._pending}.values():
            if user.email == email and not user.is_deleted:
                return replace(user)
        return None

    async def update(self, user: User) -> None:
        assert user.id is not None
        self._pending[user.id] = replace(user)

    def commit(self) -> None:
        self.committed.update(self._pending)
        self._pending.clear()

    def rollback(self) -> None:
        self._pending.clear()


class FakePasswordHasher:
    """Fake хешера пароля, реализует PasswordHasherProtocol."""

    HASH_PREFIX: Final[str] = "hashed:"
    OLD_HASH_PREFIX: Final[str] = "old:"

    async def hash(self, password: str) -> str:
        return f"{self.HASH_PREFIX}{password}"

    async def verify_and_update(self, password: str, password_hash: str) -> tuple[bool, str | None]:
        actual_hash = await self.hash(password)

        if password_hash == f"{self.OLD_HASH_PREFIX}{password}":
            return True, actual_hash

        return password_hash == actual_hash, None


class FakePasswordBlocklist:
    """Fake списка запрещенных паролей, реализует PasswordBlocklistProtocol."""

    def __init__(self, passwords: set[str]) -> None:
        self._passwords = passwords

    def is_blocked(self, password: str) -> bool:
        return password.lower() in self._passwords


class FakeRefreshSessionRepository:
    """Fake репозиторий refresh-сессий в ОП, реализует RefreshSessionRepositoryProtocol."""

    def __init__(self) -> None:
        self.committed: dict[UUID, RefreshSession] = {}
        # Изменения текущей транзакции, None - запись удалена
        self._pending: dict[UUID, RefreshSession | None] = {}

    async def add(self, session: RefreshSession) -> None:
        self._pending[session.id] = replace(session)

    async def get_by_id(self, session_id: UUID) -> RefreshSession | None:
        if session_id in self._pending:
            session = self._pending[session_id]
        else:
            session = self.committed.get(session_id)

        return replace(session) if session is not None else None

    async def rotate(
        self,
        session_id: UUID,
        old_jti: UUID,
        new_jti: UUID,
        used_at: datetime,
        expires_at: datetime,
    ) -> bool:
        session = await self.get_by_id(session_id)
        if session is None or session.current_jti != old_jti:
            return False

        self._pending[session_id] = replace(
            session, current_jti=new_jti, last_used_at=used_at, expires_at=expires_at
        )

        return True

    async def delete(self, session_id: UUID) -> None:
        self._pending[session_id] = None

    async def delete_by_user_id(self, user_id: int) -> None:
        for session_id, session in {**self.committed, **self._pending}.items():
            if session is not None and session.user_id == user_id:
                self._pending[session_id] = None

    def commit(self) -> None:
        for session_id, session in self._pending.items():
            if session is None:
                self.committed.pop(session_id, None)
            else:
                self.committed[session_id] = session

        self._pending.clear()

    def rollback(self) -> None:
        self._pending.clear()


class FakeTokenService:
    """
    Fake сервиса токенов, реализует TokenServiceProtocol.

    Данные токенов записываются через двоеточие.
    """

    @staticmethod
    def create_access(user_id: int) -> str:
        return f"access:{user_id}"

    @staticmethod
    def create_refresh(user_id: int, session_id: UUID, jti: UUID) -> str:
        return f"refresh:{user_id}:{session_id}:{jti}"

    @staticmethod
    def decode_access(token: str) -> int:
        token_parts = token.split(":")
        match token_parts:
            case ["access", user_id]:
                return int(user_id)
            case _:
                raise InvalidTokenError("Невалидный токен")

    @staticmethod
    def decode_refresh(token: str) -> RefreshTokenPayload:
        token_parts = token.split(":")
        match token_parts:
            case ["refresh", user_id, session_id, jti]:
                return RefreshTokenPayload(
                    user_id=int(user_id), session_id=UUID(session_id), jti=UUID(jti)
                )
            case _:
                raise InvalidTokenError("Невалидный токен")
