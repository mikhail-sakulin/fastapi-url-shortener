import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.exceptions import EmailAlreadyExistsError
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.username import Username
from app.infrastructure.db.repositories.user import UserRepository


_EMAIL = "user@example.com"


def _make_user(*, is_deleted: bool = False) -> User:
    """Создает пользователя без id."""
    return User(
        username=Username("new_user"),
        email=Email(_EMAIL),
        password_hash="password-hash",
        registered_ip="203.0.113.1",
        is_deleted=is_deleted,
    )


class TestUserRepository:
    async def test_saved_entity_is_read_back_from_db(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Пользователь сохраняется в БД и читается из БД по id и по email."""
        user = _make_user()

        # Создание пользователя
        async with session_factory() as session:
            new_id = await UserRepository(session).add(user)
            await session.commit()

        user.id = new_id

        # Чтение пользователя по id и по email
        async with session_factory() as session:
            repository = UserRepository(session)

            assert await repository.get_by_id(user.id) == user
            assert await repository.get_by_email(user.email) == user

    async def test_get_unknown_user_returns_none(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Для несуществующих id и email возвращается None."""
        async with session_factory() as session:
            repository = UserRepository(session)

            assert await repository.get_by_id(100) is None
            assert await repository.get_by_email(Email(_EMAIL)) is None

    async def test_duplicate_email_raises_exception(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """
        Нарушение частичного уникального индекса по email (уже есть в БД)
        вызывает EmailAlreadyExistsError.
        """
        async with session_factory() as session:
            repository = UserRepository(session)
            await repository.add(_make_user())

            with pytest.raises(EmailAlreadyExistsError):
                await repository.add(_make_user())

    async def test_deleted_user_is_hidden_and_email_is_free(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Удаленный пользователь не возвращается, его email можно снова задать."""
        async with session_factory() as session:
            repository = UserRepository(session)
            deleted_id = await repository.add(_make_user(is_deleted=True))

            assert await repository.get_by_id(deleted_id) is None
            assert await repository.get_by_email(Email(_EMAIL)) is None

            # В частичный уникальный индекс не входят удаленные пользователи
            new_id = await repository.add(_make_user())

            assert new_id != deleted_id

    async def test_get_user_for_update(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Пользователь читается с блокировкой строки."""
        async with session_factory() as session:
            repository = UserRepository(session)
            user = _make_user()
            user.id = await repository.add(user)

            assert await repository.get_by_id_for_update(user.id) == user

    async def test_update_user(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        """Изменения пользователя сохраняются в БД."""
        async with session_factory() as session:
            repository = UserRepository(session)
            user = _make_user()
            user.id = await repository.add(user)
            await session.commit()

        user.password_hash = "new-hash"
        user.record_login("203.0.113.5")

        async with session_factory() as session:
            await UserRepository(session).update(user)
            await session.commit()

        # Чтение в новой сессии - значения из БД, а не из памяти сессии
        async with session_factory() as session:
            assert await UserRepository(session).get_by_id(user.id) == user
