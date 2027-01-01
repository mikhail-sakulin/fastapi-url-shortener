from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import final
from uuid import uuid4

from app.application.exceptions import InvalidTokenError
from app.application.interfaces.token_service import TokenPair, TokenServiceProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RefreshTokensUseCase:
    """
    Use case: обновление пары токенов access и refresh по refresh-токену.

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
        token_service: TokenServiceProtocol - проверка и выпуск токенов
        refresh_ttl: timedelta - срок жизни refresh-сессии и refresh-токена
    """

    uow: UnitOfWorkProtocol
    token_service: TokenServiceProtocol
    refresh_ttl: timedelta

    async def __call__(self, refresh_token: str) -> TokenPair:
        """
        Выпускает новую пару токенов и делает прежний refresh-токен недействительным.

        Повторное использование прежнего (старого) refresh-токена может означать его кражу,
        поэтому сессия удаляется.

        Raises:
            InvalidTokenError: если токен невалиден, уже использован или сессии нет.
        """
        payload = self.token_service.decode_refresh(refresh_token)
        new_jti = uuid4()
        now = datetime.now(UTC)

        async with self.uow:
            is_rotated = await self.uow.refresh_sessions.rotate(
                session_id=payload.session_id,
                old_jti=payload.jti,
                new_jti=new_jti,
                used_at=now,
                expires_at=now + self.refresh_ttl,
            )

            if not is_rotated:
                # При отсутствии сессии удаление ничего не сделает
                await self.uow.refresh_sessions.delete(payload.session_id)

            # При коммите или ротация или удаление сессии
            await self.uow.commit()

        if not is_rotated:
            raise InvalidTokenError("Невалидный токен")

        access_token = self.token_service.create_access(payload.user_id)
        refresh_token = self.token_service.create_refresh(
            payload.user_id, payload.session_id, new_jti
        )

        return TokenPair(access_token=access_token, refresh_token=refresh_token)
