from dataclasses import replace

import pytest
from pytest_mock import MockerFixture

from app.application.exceptions import InvalidCurrentPasswordError, UserNotFoundError
from app.application.use_cases.change_password import ChangePasswordUseCase
from app.domain.exceptions import InvalidPasswordError
from tests.fakes import BLOCKED_PASSWORDS, FakePasswordHasher, FakeUnitOfWork
from tests.utils.refresh_session_utils import add_refresh_session
from tests.utils.user_utils import PASSWORD, PASSWORD_HASH, add_user


_NEW_PASSWORD = "new-strong-pass1"


class TestChangePassword:
    """Смена пароля."""

    async def test_save_new_hash_and_delete_sessions(
        self, change_password_use_case: ChangePasswordUseCase, uow: FakeUnitOfWork
    ) -> None:
        """Сохраняется хеш нового пароля, все refresh-сессии пользователя удаляются."""
        user_id = await add_user(uow)
        await add_refresh_session(uow, user_id)

        await change_password_use_case(user_id, PASSWORD, _NEW_PASSWORD)

        expected_hash = f"{FakePasswordHasher.HASH_PREFIX}{_NEW_PASSWORD}"
        assert uow.users.committed[user_id].password_hash == expected_hash
        assert uow.refresh_sessions.committed == {}

    @pytest.mark.parametrize(
        ("current_password", "new_password", "exc"),
        [
            ("wrong-pass1", _NEW_PASSWORD, InvalidCurrentPasswordError),
            (PASSWORD, "short", InvalidPasswordError),
            (PASSWORD, BLOCKED_PASSWORDS[0], InvalidPasswordError),
            (PASSWORD, PASSWORD, InvalidPasswordError),
        ],
        ids=[
            "wrong_current_password",
            "too_short_new_password",
            "blocked_new_password",
            "same_as_current_password",
        ],
    )
    async def test_reject_change(
        self,
        change_password_use_case: ChangePasswordUseCase,
        uow: FakeUnitOfWork,
        current_password: str,
        new_password: str,
        exc: type[Exception],
    ) -> None:
        """При вызове исключения пароль и сессии не меняются."""
        user_id = await add_user(uow)
        refresh_session = await add_refresh_session(uow, user_id)

        with pytest.raises(exc):
            await change_password_use_case(user_id, current_password, new_password)

        assert uow.users.committed[user_id].password_hash == PASSWORD_HASH
        assert refresh_session.id in uow.refresh_sessions.committed

    async def test_reject_deleted_user(
        self, change_password_use_case: ChangePasswordUseCase, uow: FakeUnitOfWork
    ) -> None:
        """При удаленном пользователе вызывается UserNotFoundError."""
        user_id = await add_user(uow, is_deleted=True)

        with pytest.raises(UserNotFoundError):
            await change_password_use_case(user_id, PASSWORD, _NEW_PASSWORD)

    async def test_reject_user_deleted_during_check(
        self,
        change_password_use_case: ChangePasswordUseCase,
        uow: FakeUnitOfWork,
        password_hasher: FakePasswordHasher,
        mocker: MockerFixture,
    ) -> None:
        """Если пользователя удалили, пока проверялся пароль, вызывается UserNotFoundError."""
        user_id = await add_user(uow)

        async def delete_user(password: str, password_hash: str) -> tuple[bool, None]:
            uow.users.committed[user_id] = replace(uow.users.committed[user_id], is_deleted=True)
            return True, None

        mocker.patch.object(password_hasher, "verify_and_update", side_effect=delete_user)

        with pytest.raises(UserNotFoundError):
            await change_password_use_case(user_id, PASSWORD, _NEW_PASSWORD)
