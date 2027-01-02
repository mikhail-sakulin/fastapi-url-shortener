from dataclasses import dataclass
from typing import final

from app.application.exceptions import (
    InvalidCurrentPasswordError,
    UserNotFoundError,
)
from app.application.interfaces.password_blocklist import PasswordBlocklistProtocol
from app.application.interfaces.password_hasher import PasswordHasherProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol
from app.application.services.password_validation import validate_new_password
from app.domain.exceptions import InvalidPasswordError


_ERROR_MESSAGE = "Неверный текущий пароль"


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ChangePasswordUseCase:
    """
    Use case: смена пароля с завершением всех сессий пользователя.

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
        password_hasher: PasswordHasherProtocol - проверка и хеширование паролей
        password_blocklist: PasswordBlocklistProtocol - список распространенных паролей
    """

    uow: UnitOfWorkProtocol
    password_hasher: PasswordHasherProtocol
    password_blocklist: PasswordBlocklistProtocol

    async def __call__(
        self, user_id: int, raw_current_password: str, raw_new_password: str
    ) -> None:
        """
        Меняет пароль и удаляет все refresh-сессии пользователя.

        Raises:
            InvalidPasswordError: если новый пароль невалиден, распространен или совпадает
                                  с текущим.
            InvalidCurrentPasswordError: если текущий пароль неверный.
            UserNotFoundError: если пользователя нет.
        """
        new_password = validate_new_password(raw_new_password, self.password_blocklist)

        async with self.uow:
            user = await self.uow.users.get_by_id(user_id)

        if user is None:
            raise UserNotFoundError("Пользователь не найден")

        old_hash = user.password_hash
        is_valid, _ = await self.password_hasher.verify_and_update(raw_current_password, old_hash)

        if not is_valid:
            raise InvalidCurrentPasswordError(_ERROR_MESSAGE)

        if new_password.value == raw_current_password:
            raise InvalidPasswordError("Новый пароль совпадает с текущим")

        new_hash = await self.password_hasher.hash(new_password.value)

        async with self.uow:
            # Пользователь читается заново, так как мог измениться после проверки пароля.
            # Используется пессимистичная блокировка, так как данные сначала читаются из БД,
            # и потом записываются, другая транзакция может параллельно вносить свои изменения.
            user = await self.uow.users.get_by_id_for_update(user_id)

            if user is None:
                raise UserNotFoundError("Пользователь не найден")

            if user.password_hash != old_hash:
                raise InvalidCurrentPasswordError(_ERROR_MESSAGE)

            user.password_hash = new_hash
            await self.uow.users.update(user)
            await self.uow.refresh_sessions.delete_by_user_id(user_id)
            await self.uow.commit()
