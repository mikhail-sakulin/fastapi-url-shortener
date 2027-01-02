import pytest

from app.application.exceptions import InvalidTokenError
from app.application.use_cases.get_current_user import GetCurrentUserUseCase
from tests.fakes import FakeTokenService, FakeUnitOfWork
from tests.utils.user_utils import add_user


class TestGetCurrentUser:
    """Получение пользователя по access-токену."""

    async def test_return_user_of_token(
        self,
        get_current_user_use_case: GetCurrentUserUseCase,
        uow: FakeUnitOfWork,
        token_service: FakeTokenService,
    ) -> None:
        """Возвращается пользователь, id которого записан в токене."""
        user_id = await add_user(uow)

        access_token = token_service.create_access(user_id)
        user = await get_current_user_use_case(access_token)

        assert user.id == user_id

    async def test_reject_deleted_user(
        self,
        get_current_user_use_case: GetCurrentUserUseCase,
        uow: FakeUnitOfWork,
        token_service: FakeTokenService,
    ) -> None:
        """Токен удаленного пользователя отклоняется."""
        user_id = await add_user(uow, is_deleted=True)

        with pytest.raises(InvalidTokenError):
            await get_current_user_use_case(token_service.create_access(user_id))

    async def test_reject_invalid_token(
        self, get_current_user_use_case: GetCurrentUserUseCase, uow: FakeUnitOfWork
    ) -> None:
        """Невалидный токен отклоняется без обращения к БД."""
        with pytest.raises(InvalidTokenError):
            await get_current_user_use_case("invalid")

        assert uow.entered_count == 0
