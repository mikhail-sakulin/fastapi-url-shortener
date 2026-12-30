from datetime import datetime
from typing import final
from uuid import UUID

from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.refresh_session import RefreshSession
from app.infrastructure.db.mappers.refresh_session import to_entity, to_model
from app.infrastructure.db.models.refresh_session import RefreshSessionModel


@final
class RefreshSessionRepository:
    """Репозиторий refresh-сессий, реализует RefreshSessionRepositoryProtocol."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, session: RefreshSession) -> None:
        """Добавляет refresh-сессию в БД. Транзакцию не коммитит."""
        self._session.add(to_model(session))
        await self._session.flush()

    async def get_by_id(self, session_id: UUID) -> RefreshSession | None:
        """Возвращает сессию по id или None."""
        model = await self._session.get(RefreshSessionModel, session_id)
        return to_entity(model) if model is not None else None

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
        stmt = (
            update(RefreshSessionModel)
            .where(
                RefreshSessionModel.id == session_id,
                RefreshSessionModel.current_jti == old_jti,
            )
            .values(current_jti=new_jti, last_used_at=used_at, expires_at=expires_at)
            .returning(RefreshSessionModel.id)
        )
        # .scalar() возвращает значение первой колонки (id) первой строки (метод позволяет
        # возвращать несколько строк (кроме первой остальные будут проигнорированы, исключения не
        # будет), но, так как выборка по id, то вернется строго одна строка) или None
        return await self._session.scalar(stmt) is not None

    async def delete(self, session_id: UUID) -> None:
        """Удаляет refresh-сессию."""
        await self._session.execute(
            delete(RefreshSessionModel).where(RefreshSessionModel.id == session_id)
        )

    async def delete_by_user_id(self, user_id: int) -> None:
        """Удаляет все сессии пользователя."""
        await self._session.execute(
            delete(RefreshSessionModel).where(RefreshSessionModel.user_id == user_id)
        )
