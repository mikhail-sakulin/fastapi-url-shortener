from dataclasses import dataclass
from typing import Protocol, final
from uuid import UUID


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RefreshTokenPayload:
    """
    Данные из refresh-токена, DTO.

    Поля экземпляров:
        user_id: int - id пользователя (поле sub в JWT)
        session_id: UUID - id сессии входа (поле sid в JWT)
        jti: UUID - уникальный идентификатор refresh-токена
    """

    user_id: int
    session_id: UUID
    jti: UUID


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TokenPair:
    """Access и refresh токены, выдаваемые клиенту, DTO."""

    access_token: str
    refresh_token: str


class TokenServiceProtocol(Protocol):
    """Протокол выпуска и проверки токенов."""

    def create_access(self, user_id: int) -> str:
        """Выпускает access-токен."""
        ...

    def create_refresh(self, user_id: int, session_id: UUID, jti: UUID) -> str:
        """Выпускает refresh-токен для сессии."""
        ...

    def decode_access(self, token: str) -> int:
        """
        Проверяет access-токен и возвращает id пользователя.

        Raises:
            InvalidTokenError: если токен невалиден.
        """
        ...

    def decode_refresh(self, token: str) -> RefreshTokenPayload:
        """
        Проверяет refresh-токен и возвращает его данные.

        Raises:
            InvalidTokenError: если токен невалиден.
        """
        ...
