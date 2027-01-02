from dataclasses import dataclass
from typing import final

from app.application.interfaces.password_blocklist import PasswordBlocklistProtocol
from app.application.interfaces.password_hasher import PasswordHasherProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol
from app.application.services.password_validation import validate_new_password
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.username import Username


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterUserUseCase:
    """
    Use case: регистрация пользователя.

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
        password_hasher: PasswordHasherProtocol - хеширование паролей
        password_blocklist: PasswordBlocklistProtocol - список распространенных паролей
    """

    uow: UnitOfWorkProtocol
    password_hasher: PasswordHasherProtocol
    password_blocklist: PasswordBlocklistProtocol

    async def __call__(
        self, raw_username: str, raw_email: str, raw_password: str, client_ip: str
    ) -> User:
        """
        Регистрирует пользователя и возвращает его с присвоенным БД id.

        Raises:
            InvalidUsernameError: если username невалиден.
            InvalidEmailError: если email невалиден.
            InvalidPasswordError: если пароль невалиден или слишком распространен.
            EmailAlreadyExistsError: если email уже занят.
        """
        username_vo = Username(raw_username)
        email_vo = Email(raw_email)

        password_vo = validate_new_password(raw_password, self.password_blocklist)

        # Медленное хеширование пароля до начала транзакции
        password_hash = await self.password_hasher.hash(password_vo.value)

        user = User(
            username=username_vo,
            email=email_vo,
            password_hash=password_hash,
            registered_ip=client_ip,
        )

        async with self.uow:
            user_id = await self.uow.users.add(user)
            await self.uow.commit()

        user.id = user_id
        return user
