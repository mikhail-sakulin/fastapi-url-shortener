from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.entities.refresh_session import RefreshSession
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.username import Username
from app.infrastructure.db.repositories.refresh_session import RefreshSessionRepository
from app.infrastructure.db.repositories.user import UserRepository


async def _add_user_to_db(session: AsyncSession) -> int:
    """Создает пользователя в БД в рамках транзакции без коммита."""
    user = User(
        username=Username("new_user"),
        email=Email("user@example.com"),
        password_hash="some-hash",
        registered_ip="203.0.113.1",
    )
    return await UserRepository(session).add(user)


def _make_refresh_session(user_id: int) -> RefreshSession:
    """Создает refresh-сессию для пользователя, чей user_id передали."""
    return RefreshSession(
        id=uuid4(),
        user_id=user_id,
        current_jti=uuid4(),
        ip="203.0.113.1",
        expires_at=datetime.now(UTC) + timedelta(days=14),
    )


class TestRefreshSessionRepository:
    async def test_rotate_only_with_current_jti(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """
        jti сессии меняется только при передаче текущего актуального jti, при передаче
        старого неактуального jti значение в БД не меняется.
        """
        # Создание пользователя и refresh-сессии
        async with session_factory() as session:
            user_id = await _add_user_to_db(session)
            repository = RefreshSessionRepository(session)
            refresh_session = _make_refresh_session(user_id)

            await repository.add(refresh_session)
            await session.commit()

        # Обновление refresh-сессии
        old_jti = refresh_session.current_jti
        new_jti = uuid4()
        used_at = datetime.now(UTC)
        expires_at = used_at + timedelta(days=14)

        async with session_factory() as session:
            repository = RefreshSessionRepository(session)

            assert await repository.rotate(
                refresh_session.id, old_jti, new_jti, used_at, expires_at
            )
            assert not await repository.rotate(
                refresh_session.id, old_jti, uuid4(), used_at, expires_at
            )
            await session.commit()

        # Проверка обновленной refresh-сессии
        async with session_factory() as session:
            found_refresh_session = await RefreshSessionRepository(session).get_by_id(
                refresh_session.id
            )

        assert found_refresh_session is not None
        assert found_refresh_session.current_jti == new_jti
        assert found_refresh_session.expires_at == expires_at
        assert found_refresh_session.last_used_at == used_at

    async def test_delete_all_sessions_of_user(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Удаляются все сессии пользователя."""
        # Создание пользователя и двух сессий
        async with session_factory() as session:
            repository = RefreshSessionRepository(session)
            user_id = await _add_user_to_db(session)
            first_refresh_session = _make_refresh_session(user_id)
            second_refresh_session = _make_refresh_session(user_id)

            await repository.add(first_refresh_session)
            await repository.add(second_refresh_session)
            await session.commit()

        # Удаление всех сессий пользователя
        async with session_factory() as session:
            await RefreshSessionRepository(session).delete_by_user_id(user_id)
            await session.commit()

        # Проверка удаления обеих сессий
        async with session_factory() as session:
            repository = RefreshSessionRepository(session)

            assert await repository.get_by_id(first_refresh_session.id) is None
            assert await repository.get_by_id(second_refresh_session.id) is None

    async def test_delete_session_by_id(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Удаляется только сессия с переданным id."""
        # Создание пользователя и двух сессий
        async with session_factory() as session:
            repository = RefreshSessionRepository(session)
            user_id = await _add_user_to_db(session)
            first_refresh_session = _make_refresh_session(user_id)
            second_refresh_session = _make_refresh_session(user_id)

            await repository.add(first_refresh_session)
            await repository.add(second_refresh_session)
            await session.commit()

        # Удаление первой сессии
        async with session_factory() as session:
            await RefreshSessionRepository(session).delete(first_refresh_session.id)
            await session.commit()

        # Проверка, что удалилась только первая сессия
        async with session_factory() as session:
            repository = RefreshSessionRepository(session)

            assert await repository.get_by_id(first_refresh_session.id) is None
            assert await repository.get_by_id(second_refresh_session.id) is not None
