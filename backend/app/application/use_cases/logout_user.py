from dataclasses import dataclass
from typing import final

from app.application.exceptions import InvalidTokenError
from app.application.interfaces.token_service import TokenServiceProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class LogoutUserUseCase:
    """
    Use case: выход пользователя, удаление refresh-сессии.

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
        token_service: TokenServiceProtocol - валидация refresh-токена
    """

    uow: UnitOfWorkProtocol
    token_service: TokenServiceProtocol

    async def __call__(self, refresh_token: str) -> None:
        """
        Удаляет сессию, к которой относится refresh-токен.

        Невалидный токен игнорируется. Выданный access-токен действует до окончания своего срока.
        """
        try:
            payload = self.token_service.decode_refresh(refresh_token)
        except InvalidTokenError:
            return

        async with self.uow:
            await self.uow.refresh_sessions.delete(payload.session_id)
            await self.uow.commit()
