from datetime import UTC, datetime, timedelta
from typing import Any, Final, final
from uuid import UUID, uuid4

import jwt

from app.application.exceptions import InvalidTokenError
from app.application.interfaces.token_service import RefreshTokenPayload


_ALGORITHM: Final[str] = "HS256"
_ACCESS_TYPE: Final[str] = "access"
_REFRESH_TYPE: Final[str] = "refresh"


@final
class JwtTokenService:
    """Токены в формате JWT, реализует TokenServiceProtocol."""

    def __init__(self, secret_key: str, access_ttl_seconds: int, refresh_ttl_seconds: int) -> None:
        self._secret_key = secret_key
        self._access_ttl = timedelta(seconds=access_ttl_seconds)
        self._refresh_ttl = timedelta(seconds=refresh_ttl_seconds)

    def create_access(self, user_id: int) -> str:
        """Выпускает access-токен."""
        claims = {"sub": str(user_id), "type": _ACCESS_TYPE, "jti": str(uuid4())}
        return self._encode(claims, self._access_ttl)

    def create_refresh(self, user_id: int, session_id: UUID, jti: UUID) -> str:
        """
        Выпускает refresh-токен для сессии.

        Jti для refresh передается, так как use case, использующий сервис, должен
        также записать его в current_jti сессии в БД.
        """
        claims = {
            "sub": str(user_id),
            "type": _REFRESH_TYPE,
            "jti": str(jti),
            "sid": str(session_id),
        }
        return self._encode(claims, self._refresh_ttl)

    def decode_access(self, token: str) -> int:
        """Проверяет access-токен и возвращает id пользователя."""
        payload = self._decode(token, _ACCESS_TYPE)
        return int(payload["sub"])

    def decode_refresh(self, token: str) -> RefreshTokenPayload:
        """Проверяет refresh-токен и возвращает его данные."""
        payload = self._decode(token, _REFRESH_TYPE, extra_claims=("sid",))
        return RefreshTokenPayload(
            user_id=int(payload["sub"]),
            session_id=UUID(payload["sid"]),
            jti=UUID(payload["jti"]),
        )

    def _encode(self, claims: dict[str, str], ttl: timedelta) -> str:
        """Добавляет время выпуска и окончания действия токена в payload, подписывает токен."""
        now = datetime.now(UTC)
        payload = {**claims, "iat": now, "exp": now + ttl}
        return jwt.encode(payload, self._secret_key, algorithm=_ALGORITHM)

    def _decode(
        self, token: str, token_type: str, extra_claims: tuple[str, ...] = ()
    ) -> dict[str, Any]:
        """
        Проверяет подпись, срок действия, набор полей и тип токена.

        extra_claims - дополнительные обязательные поля токена, передается sid для refresh.
        """
        try:
            payload: dict[str, Any] = jwt.decode(
                token,
                self._secret_key,
                algorithms=[_ALGORITHM],
                options={"require": ["sub", "type", "jti", "iat", "exp", *extra_claims]},
            )
        except jwt.InvalidTokenError as exc:
            raise InvalidTokenError("Невалидный токен") from exc

        if payload["type"] != token_type:
            raise InvalidTokenError("Неверный тип токена")

        return payload
