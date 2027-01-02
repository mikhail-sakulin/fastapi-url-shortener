from dataclasses import dataclass
from typing import final

from app.application.interfaces.uow import UnitOfWorkProtocol


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class LogoutAllSessionsUseCase:
    """
    Use case: выход пользователя со всех устройств, удаление всех его refresh-сессий.

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
    """

    uow: UnitOfWorkProtocol

    async def __call__(self, user_id: int) -> None:
        """
        Удаляет все сессии пользователя.

        Выданные access-токены действуют до окончания своего срока.
        """
        async with self.uow:
            await self.uow.refresh_sessions.delete_by_user_id(user_id)
            await self.uow.commit()
