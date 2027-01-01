from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import final
from uuid import uuid4

from app.application.exceptions import InvalidCredentialsError
from app.application.interfaces.password_hasher import PasswordHasherProtocol
from app.application.interfaces.token_service import TokenPair, TokenServiceProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol
from app.domain.entities.refresh_session import RefreshSession
from app.domain.exceptions import InvalidEmailError
from app.domain.value_objects.email import Email


_ERROR_MESSAGE = "Неверный email или пароль"


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class LoginUserUseCase:
    """
    Use case: вход пользователя по email и паролю.

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
        password_hasher: PasswordHasherProtocol - проверка пароля
        token_service: TokenServiceProtocol - выпуск токенов
        refresh_ttl: timedelta - срок жизни refresh-сессии
        dummy_password_hash: str - фиктивный хеш для выравнивания времени ответа
                                   при несуществующем email
    """

    uow: UnitOfWorkProtocol
    password_hasher: PasswordHasherProtocol
    token_service: TokenServiceProtocol
    refresh_ttl: timedelta
    dummy_password_hash: str

    async def __call__(self, raw_email: str, raw_password: str, client_ip: str) -> TokenPair:
        """
        Проверяет пароль, создает сессию и выпускает токены.

        Формат пароля не валидируется, а только сравниваются хеши, чтобы при смене формата
        пароля старые пользователи смогли войти.

        Raises:
            InvalidCredentialsError: если email или пароль неверный.
        """
        try:
            email = Email(raw_email)
        except InvalidEmailError as exc:
            raise InvalidCredentialsError(_ERROR_MESSAGE) from exc

        async with self.uow:
            user = await self.uow.users.get_by_email(email)

        # Проверка пароля и для несуществующего пользователя (введен неизвестный email), чтобы
        # по времени ответа нельзя было понять, зарегистрирован ли пользователь.
        old_hash = user.password_hash if user else self.dummy_password_hash
        is_valid, new_hash = await self.password_hasher.verify_and_update(raw_password, old_hash)

        if user is None or user.id is None or not is_valid:
            raise InvalidCredentialsError(_ERROR_MESSAGE)

        session_id, jti = uuid4(), uuid4()

        async with self.uow:
            # Пользователь читается заново, так как мог измениться после проверки пароля.
            # Используется пессимистичная блокировка, так как данные сначала читаются из БД,
            # и потом записываются, другая транзакция может параллельно вносить свои изменения.
            user = await self.uow.users.get_by_id_for_update(user.id)
            if user is None or user.id is None or user.password_hash != old_hash:
                raise InvalidCredentialsError(_ERROR_MESSAGE)

            # Задаются время и IP-адрес входа
            user.record_login(client_ip)

            # В случае изменения настроек хешера пароля вернется новый хеш, тогда он обновляется
            if new_hash is not None:
                user.password_hash = new_hash

            # Обновление пользователя
            await self.uow.users.update(user)
            # Создание refresh-сессии
            await self.uow.refresh_sessions.add(
                RefreshSession(
                    id=session_id,
                    user_id=user.id,
                    current_jti=jti,
                    ip=client_ip,
                    expires_at=datetime.now(UTC) + self.refresh_ttl,
                )
            )
            await self.uow.commit()

        return TokenPair(
            access_token=self.token_service.create_access(user.id),
            refresh_token=self.token_service.create_refresh(user.id, session_id, jti),
        )
