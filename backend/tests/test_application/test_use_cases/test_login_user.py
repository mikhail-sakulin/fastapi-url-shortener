from dataclasses import replace

import pytest
from pytest_mock import MockerFixture

from app.application.exceptions import InvalidCredentialsError
from app.application.use_cases.login_user import LoginUserUseCase
from tests.fakes import DUMMY_PASSWORD_HASH, FakePasswordHasher, FakeTokenService, FakeUnitOfWork
from tests.utils.user_utils import EMAIL, IP, PASSWORD, PASSWORD_HASH, add_user


class TestLoginUser:
    async def test_create_session_and_return_tokens(
        self,
        login_user_use_case: LoginUserUseCase,
        uow: FakeUnitOfWork,
        token_service: FakeTokenService,
    ) -> None:
        """Создается сессия, refresh-токен содержит ее id, задается время входа и IP."""
        user_id = await add_user(uow)

        tokens = await login_user_use_case(EMAIL, PASSWORD, IP)

        payload_refresh = token_service.decode_refresh(tokens.refresh_token)
        session = uow.refresh_sessions.committed[payload_refresh.session_id]
        user = uow.users.committed[user_id]

        assert token_service.decode_access(tokens.access_token) == user_id
        assert session.user_id == user_id
        assert session.current_jti == payload_refresh.jti
        assert user.last_login_at is not None
        assert user.last_login_ip == IP

    @pytest.mark.parametrize(
        ("email", "password"),
        [
            ("unknown@example.com", PASSWORD),
            ("not-email", PASSWORD),
            (EMAIL, "wrong-pass1"),
        ],
    )
    async def test_reject_invalid_credentials(
        self,
        login_user_use_case: LoginUserUseCase,
        uow: FakeUnitOfWork,
        email: str,
        password: str,
    ) -> None:
        """При неверных данных логин не выполняется, refresh-сессия не создается."""
        await add_user(uow)

        with pytest.raises(InvalidCredentialsError):
            await login_user_use_case(email, password, IP)

        assert uow.refresh_sessions.committed == {}

    async def test_verify_password_for_unknown_email(
        self,
        login_user_use_case: LoginUserUseCase,
        password_hasher: FakePasswordHasher,
        mocker: MockerFixture,
    ) -> None:
        """Для неизвестного email пароль проверяется по фиктивному хешу."""
        # mocker.spy - не подменяет настоящую работу метода, позволяя проверять его вызов
        verify_and_update_spy = mocker.spy(password_hasher, "verify_and_update")

        with pytest.raises(InvalidCredentialsError):
            await login_user_use_case(EMAIL, PASSWORD, IP)

        verify_and_update_spy.assert_awaited_once_with(PASSWORD, DUMMY_PASSWORD_HASH)

    async def test_update_old_hash(
        self, login_user_use_case: LoginUserUseCase, uow: FakeUnitOfWork
    ) -> None:
        """Устаревший хеш пароля перезаписывается новым."""
        old_hash = f"{FakePasswordHasher.OLD_HASH_PREFIX}{PASSWORD}"
        user_id = await add_user(uow, password_hash=old_hash)

        await login_user_use_case(EMAIL, PASSWORD, IP)

        assert uow.users.committed[user_id].password_hash == PASSWORD_HASH

    async def test_reject_password_changed_during_check(
        self,
        login_user_use_case: LoginUserUseCase,
        uow: FakeUnitOfWork,
        password_hasher: FakePasswordHasher,
        mocker: MockerFixture,
    ) -> None:
        """Если пароль сменили, пока он проверялся, вход отклоняется."""
        user_id = await add_user(uow)

        async def change_password(password: str, password_hash: str) -> tuple[bool, None]:
            user = uow.users.committed[user_id]
            uow.users.committed[user_id] = replace(user, password_hash="hashed:other-pass1")
            return True, None

        # Вместо метода verify_and_update выполнится change_password
        mocker.patch.object(password_hasher, "verify_and_update", side_effect=change_password)

        with pytest.raises(InvalidCredentialsError):
            await login_user_use_case(EMAIL, PASSWORD, IP)

        assert uow.refresh_sessions.committed == {}
