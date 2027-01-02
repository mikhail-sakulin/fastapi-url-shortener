from typing import Final
from uuid import uuid4

from app.application.use_cases.logout_user import LogoutUserUseCase
from tests.fakes import FakeTokenService, FakeUnitOfWork
from tests.utils.refresh_session_utils import add_refresh_session


_USER_ID: Final[int] = 1


class TestLogoutUser:
    """Выход пользователя."""

    async def test_delete_only_current_session(
        self,
        logout_user_use_case: LogoutUserUseCase,
        uow: FakeUnitOfWork,
        token_service: FakeTokenService,
    ) -> None:
        """Удаляется только сессия из refresh-токена, остальные сессии пользователя остаются."""
        current_session = await add_refresh_session(uow, _USER_ID)
        other_session = await add_refresh_session(uow, _USER_ID)
        token = token_service.create_refresh(
            _USER_ID, current_session.id, current_session.current_jti
        )

        await logout_user_use_case(token)

        assert current_session.id not in uow.refresh_sessions.committed
        assert other_session.id in uow.refresh_sessions.committed

    async def test_delete_session_by_rotated_token(
        self,
        logout_user_use_case: LogoutUserUseCase,
        uow: FakeUnitOfWork,
        token_service: FakeTokenService,
    ) -> None:
        """Токен с уже замененным jti (предыдущий refresh-токен) тоже удаляет сессию."""
        refresh_session = await add_refresh_session(uow, _USER_ID)
        old_token = token_service.create_refresh(_USER_ID, refresh_session.id, uuid4())

        await logout_user_use_case(old_token)

        assert refresh_session.id not in uow.refresh_sessions.committed

    async def test_ignore_invalid_token(
        self, logout_user_use_case: LogoutUserUseCase, uow: FakeUnitOfWork
    ) -> None:
        """Невалидный токен не вызывает исключения и обращения к БД."""
        await logout_user_use_case("invalid")

        assert uow.entered_count == 0
