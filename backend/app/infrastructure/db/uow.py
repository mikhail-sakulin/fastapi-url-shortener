from types import TracebackType
from typing import Self, final

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.interfaces.repositories import (
    RefreshSessionRepositoryProtocol,
    ShortUrlRepositoryProtocol,
    UserRepositoryProtocol,
)
from app.infrastructure.db.repositories.refresh_session import RefreshSessionRepository
from app.infrastructure.db.repositories.short_url import ShortUrlRepository
from app.infrastructure.db.repositories.user import UserRepository


@final
class SqlAlchemyUnitOfWork:
    """
    Unit of Work на SQLAlchemy, реализует UnitOfWorkProtocol.

    Один экземпляр на один запрос.
    """

    short_urls: ShortUrlRepositoryProtocol
    users: UserRepositoryProtocol
    refresh_sessions: RefreshSessionRepositoryProtocol

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> Self:
        """Создает сессию и репозитории. Транзакция начинается при первом запросе."""
        session = self._session_factory()
        self._session = session
        self.short_urls = ShortUrlRepository(session)
        self.users = UserRepository(session)
        self.refresh_sessions = RefreshSessionRepository(session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Закрывает сессию. Незакоммиченная транзакция откатывается."""
        # .close() откатывает открытую транзакцию и возвращает соединение в пул
        if self._session is not None:
            await self._session.close()
            self._session = None

    async def commit(self) -> None:
        """Коммитит транзакцию."""
        if self._session is None:
            # Никем не обрабатывается, так как это баг в коде. При вызове будет 500-ый ответ.
            raise RuntimeError("commit() можно вызывать только внутри блока async with")
        await self._session.commit()
