from datetime import UTC, datetime
from typing import Final
from uuid import uuid4

import pytest

from app.application.exceptions import InvalidTokenError
from app.application.use_cases.refresh_tokens import RefreshTokensUseCase
from app.domain.entities.refresh_session import RefreshSession
from tests.fakes import FakeTokenService, FakeUnitOfWork


_USER_ID: Final[int] = 1


async def _add_refresh_session(uow: FakeUnitOfWork) -> RefreshSession:
    """Создает refresh-сессию через fake uow."""
    refresh_session = RefreshSession(
        id=uuid4(),
        user_id=_USER_ID,
        current_jti=uuid4(),
        ip="127.0.0.1",
        expires_at=datetime.now(UTC),
    )
    async with uow:
        await uow.refresh_sessions.add(refresh_session)
        await uow.commit()

    return refresh_session


class TestRefreshTokens:
    """Обновление пары токенов."""

    async def test_rotate_refresh_token(
        self,
        refresh_tokens_use_case: RefreshTokensUseCase,
        uow: FakeUnitOfWork,
        token_service: FakeTokenService,
    ) -> None:
        """Выдается новая пара токенов, сессия получает новый jti и продлевается."""
        refresh_session = await _add_refresh_session(uow)
        old_token = token_service.create_refresh(
            _USER_ID, refresh_session.id, refresh_session.current_jti
        )

        tokens = await refresh_tokens_use_case(old_token)

        payload = token_service.decode_refresh(tokens.refresh_token)
        saved_refresh_session = uow.refresh_sessions.committed[refresh_session.id]

        assert payload.session_id == refresh_session.id
        assert payload.jti != refresh_session.current_jti
        assert saved_refresh_session.current_jti == payload.jti
        assert saved_refresh_session.expires_at > refresh_session.expires_at
        assert token_service.decode_access(tokens.access_token) == _USER_ID

    async def test_delete_session_on_token_reuse(
        self,
        refresh_tokens_use_case: RefreshTokensUseCase,
        uow: FakeUnitOfWork,
        token_service: FakeTokenService,
    ) -> None:
        """Повторное использование старого токена удаляет сессию, новый токен тоже не работает."""
        refresh_session = await _add_refresh_session(uow)
        old_token = token_service.create_refresh(
            _USER_ID, refresh_session.id, refresh_session.current_jti
        )
        tokens = await refresh_tokens_use_case(old_token)

        with pytest.raises(InvalidTokenError):
            await refresh_tokens_use_case(old_token)

        assert refresh_session.id not in uow.refresh_sessions.committed

        with pytest.raises(InvalidTokenError):
            await refresh_tokens_use_case(tokens.refresh_token)

    async def test_reject_token_without_session(
        self,
        refresh_tokens_use_case: RefreshTokensUseCase,
        token_service: FakeTokenService,
    ) -> None:
        """Токен несуществующей сессии отклоняется."""
        token = token_service.create_refresh(_USER_ID, uuid4(), uuid4())

        with pytest.raises(InvalidTokenError):
            await refresh_tokens_use_case(token)

    async def test_reject_invalid_token(
        self, refresh_tokens_use_case: RefreshTokensUseCase
    ) -> None:
        """Невалидный токен отклоняется."""
        with pytest.raises(InvalidTokenError):
            await refresh_tokens_use_case("invalid")
