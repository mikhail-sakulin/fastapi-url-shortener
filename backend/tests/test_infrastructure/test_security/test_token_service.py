from uuid import uuid4

import pytest

from app.application.exceptions import InvalidTokenError
from app.application.interfaces.token_service import RefreshTokenPayload
from app.infrastructure.security.token_service import JwtTokenService


# Ключи для тестов, не короче 32 байт (при str.encode("utf-8") (в jwt.encode()) на
# каждый символ выделяются от 1 до 4 байт).
_JWT_SECRET_KEY = "test-jwt-key-not-secret-test-jwt-key"
_OTHER_JWT_SECRET_KEY = "other-test-jwt-key-not-secret-test-jwt-key"


def _make_token_service(key: str = _JWT_SECRET_KEY, ttl_seconds: int = 60) -> JwtTokenService:
    """Создает экземпляр JwtTokenService для тестов."""
    return JwtTokenService(key, access_ttl_seconds=ttl_seconds, refresh_ttl_seconds=ttl_seconds)


class TestJwtTokenService:
    def test_return_user_id_from_access_token(self) -> None:
        """Из access-токена читается id пользователя."""
        service = _make_token_service()
        user_id = 5

        access_token = service.create_access(user_id)

        assert service.decode_access(access_token) == user_id

    def test_return_payload_from_refresh_token(self) -> None:
        """Из refresh-токена читаются id пользователя, id текущей сессии и jti."""
        service = _make_token_service()
        session_id, jti = uuid4(), uuid4()
        user_id = 5

        refresh_token = service.create_refresh(user_id, session_id, jti)

        expected_payload = RefreshTokenPayload(user_id=user_id, session_id=session_id, jti=jti)
        payload: RefreshTokenPayload = service.decode_refresh(refresh_token)

        assert payload == expected_payload

    def test_reject_refresh_token_as_access(self) -> None:
        """Refresh-токен нельзя использовать вместо access."""
        service = _make_token_service()
        user_id = 5

        refresh_token = service.create_refresh(user_id, uuid4(), uuid4())

        with pytest.raises(InvalidTokenError):
            service.decode_access(refresh_token)

    def test_reject_access_token_as_refresh(self) -> None:
        """Access-токен нельзя использовать вместо refresh."""
        service = _make_token_service()
        user_id = 5

        access_token = service.create_access(user_id)

        with pytest.raises(InvalidTokenError):
            service.decode_refresh(access_token)

    @pytest.mark.parametrize(
        "access_token",
        [
            _make_token_service(ttl_seconds=-1).create_access(5),  # access просрочен
            _make_token_service(key=_OTHER_JWT_SECRET_KEY).create_access(5),  # неверный ключ
            "not-a-token",  # неверный формат токена (правильный <Base64>.<Base64>.<Base64>)
        ],
        ids=["expired", "wrong_key", "invalid_format"],
    )
    def test_reject_invalid_token(self, access_token: str) -> None:
        """Просроченный, чужой или неверный токены отклоняются."""
        with pytest.raises(InvalidTokenError):
            _make_token_service().decode_access(access_token)
