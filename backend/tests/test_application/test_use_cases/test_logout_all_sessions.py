from app.application.use_cases.logout_all_sessions import LogoutAllSessionsUseCase
from tests.fakes import FakeUnitOfWork
from tests.utils.refresh_session_utils import add_refresh_session


class TestLogoutAllSessions:
    """Выход со всех устройств."""

    async def test_delete_only_sessions_of_user(self, uow: FakeUnitOfWork) -> None:
        """Удаляются все refresh-сессии только конкретного пользователя."""
        user_id = 1
        other_user_id = 2

        await add_refresh_session(uow, user_id=user_id)
        await add_refresh_session(uow, user_id=user_id)
        other_session = await add_refresh_session(uow, user_id=other_user_id)

        await LogoutAllSessionsUseCase(uow=uow)(user_id=user_id)

        assert list(uow.refresh_sessions.committed) == [other_session.id]
