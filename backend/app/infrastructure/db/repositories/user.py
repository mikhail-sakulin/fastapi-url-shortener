from typing import final

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.exceptions import EmailAlreadyExistsError
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.infrastructure.db.mappers.user import to_entity, to_model
from app.infrastructure.db.models.user import UQ_INDEX_USERS_ACTIVE_EMAIL, UserModel


@final
class UserRepository:
    """Репозиторий пользователей на SQLAlchemy, реализует UserRepositoryProtocol."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, user: User) -> int:
        """
        Добавляет пользователя и возвращает id. Транзакцию не коммитит.

        Raises:
            EmailAlreadyExistsError: если email уже занят.
        """
        model = to_model(user)
        self._session.add(model)

        try:
            await self._session.flush()
        # sqlalchemy.exc.IntegrityError - исключение из SQLAlchemy
        except IntegrityError as e:
            # Исходное исключение asyncpg с именем нарушенного ограничения.
            #
            # e.orig - sqlalchemy.dialects.postgresql.asyncpg.Error - исключение исключение в
            # формате DBAPI 2.0 внутреннего адаптера SQLAlchemy, имитирующего синхронный интерфейс
            # DBAPI поверх драйвера asyncpg. SQLAlchemy построена по стандарту для работы с БД
            # DBAPI 2.0 (для библиотек (драйверов) python, работающих с БД). Asyncpg не соблюдает
            # стандарт DBAPI, поэтому для этого драйвера в Алхимии написан адаптер.
            #
            # e.orig.__cause__ - asyncpg.exceptions.UniqueViolationError - исключение драйвера
            # asyncpg, содержащее constraint_name.
            #
            # При синхронном драйвере psycopg2 исходное исключение драйвера psycopg2 находилась бы
            # сразу в e.orig.
            #
            # В Python 3 при raise NewError from old_error исходное исключение сохраняется в
            # атрибуте __cause__. Алхимия создавалась при Python 2, поэтому, чтобы не терять
            # исходное исключение, его помещали в .orig.
            cause_driver_exception = getattr(e.orig, "__cause__", None)

            # Проверка constraint_name у исходного исключения драйвера asyncpg, в атрибуте хранится
            # имя нарушенного ограничения или уникального индекса, записанное PostgreSQL.
            if (
                getattr(cause_driver_exception, "constraint_name", None)
                == UQ_INDEX_USERS_ACTIVE_EMAIL
            ):
                raise EmailAlreadyExistsError("Email уже занят") from e

            raise

        return model.id

    async def get_by_id(self, user_id: int) -> User | None:
        """Возвращает неудаленного пользователя по id или None."""
        stmt = select(UserModel).where(UserModel.id == user_id, UserModel.is_deleted.is_(False))
        model = await self._session.scalar(stmt)
        return to_entity(model) if model is not None else None

    async def get_by_id_for_update(self, user_id: int) -> User | None:
        """
        Возвращает неудаленного пользователя по id или None и блокирует
        строку (SELECT ... FOR UPDATE).
        """
        stmt = (
            select(UserModel)
            .where(UserModel.id == user_id, UserModel.is_deleted.is_(False))
            .with_for_update()
        )
        model = await self._session.scalar(stmt)
        return to_entity(model) if model is not None else None

    async def get_by_email(self, email: Email) -> User | None:
        """Возвращает неудаленного пользователя по email или None."""
        stmt = select(UserModel).where(
            UserModel.email == email.value, UserModel.is_deleted.is_(False)
        )
        result = await self._session.execute(stmt)
        # Берет значение первой колонки (UserModel) из строки результата или возвращает None,
        # если записей 0. При наличии 2 и более записей вызывается MultipleResultsFound.
        model = result.scalar_one_or_none()
        return to_entity(model) if model is not None else None

    async def update(self, user: User) -> None:
        """Сохраняет изменения пользователя. Транзакцию не коммитит."""
        stmt = (
            update(UserModel)
            .where(UserModel.id == user.id)
            .values(
                username=user.username.value,
                email=user.email.value,
                password_hash=user.password_hash,
                last_login_at=user.last_login_at,
                last_login_ip=user.last_login_ip,
                is_deleted=user.is_deleted,
                deleted_at=user.deleted_at,
            )
        )
        await self._session.execute(stmt)
