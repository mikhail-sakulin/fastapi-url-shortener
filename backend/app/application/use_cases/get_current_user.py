from dataclasses import dataclass
from typing import final

from app.application.exceptions import InvalidTokenError
from app.application.interfaces.token_service import TokenServiceProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol
from app.domain.entities.user import User


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetCurrentUserUseCase:
    """
    Use case: получение пользователя по access-токену.

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
        token_service: TokenServiceProtocol - валидация access-токена
    """

    uow: UnitOfWorkProtocol
    token_service: TokenServiceProtocol

    async def __call__(self, access_token: str) -> User:
        """
        Возвращает неудаленного пользователя, которому выдан access-токен.

        Raises:
            InvalidTokenError: если токен невалиден или пользователя нет.
        """
        user_id = self.token_service.decode_access(access_token)

        async with self.uow:
            user = await self.uow.users.get_by_id(user_id)

        if user is None:
            raise InvalidTokenError("Невалидный токен")

        return user
