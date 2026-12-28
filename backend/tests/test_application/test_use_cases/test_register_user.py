import pytest

from app.application.exceptions import EmailAlreadyExistsError
from app.application.use_cases.register_user import RegisterUserUseCase
from app.domain.exceptions import (
    DomainError,
    InvalidEmailError,
    InvalidPasswordError,
    InvalidUsernameError,
)
from app.domain.value_objects.username import Username
from tests.fakes import BLOCKED_PASSWORDS, FakePasswordHasher, FakeUnitOfWork


_USERNAME = "new_user"
_EMAIL = "user@example.com"
_PASSWORD = "strong-pass1"
_IP = "203.0.113.1"


class TestRegisterUser:
    async def test_saves_user_with_password_hash(
        self,
        register_user_use_case: RegisterUserUseCase,
        uow: FakeUnitOfWork,
        password_hasher: FakePasswordHasher,
    ) -> None:
        """Регистрация пользователя с хешированием пароля."""
        user = await register_user_use_case(_USERNAME, _EMAIL, _PASSWORD, _IP)

        assert user.id is not None
        assert uow.users.committed[user.id] == user
        assert user.registered_ip == _IP

        assert user.password_hash != _PASSWORD
        is_valid, _ = await password_hasher.verify_and_update(_PASSWORD, user.password_hash)
        assert is_valid

    async def test_duplicate_email_is_rejected(
        self, register_user_use_case: RegisterUserUseCase, uow: FakeUnitOfWork
    ) -> None:
        """Регистрация отклоняется, если email уже занят."""
        await register_user_use_case(_USERNAME, _EMAIL, _PASSWORD, _IP)

        with pytest.raises(EmailAlreadyExistsError):
            await register_user_use_case("other_user", _EMAIL.upper(), _PASSWORD, _IP)

        assert len(uow.users.committed) == 1

    @pytest.mark.parametrize(
        ("username", "email", "password", "exc"),
        [
            ("a" * (Username.MIN_LENGTH - 1), _EMAIL, _PASSWORD, InvalidUsernameError),
            (_USERNAME, "not-email", _PASSWORD, InvalidEmailError),
            (_USERNAME, _EMAIL, "short", InvalidPasswordError),
            (_USERNAME, _EMAIL, BLOCKED_PASSWORDS[0], InvalidPasswordError),
        ],
    )
    async def test_invalid_data_never_reaches_db(
        self,
        register_user_use_case: RegisterUserUseCase,
        uow: FakeUnitOfWork,
        username: str,
        email: str,
        password: str,
        exc: type[DomainError],
    ) -> None:
        """При невалидных параметрах вызывается исключение до открытия транзакции uow."""
        with pytest.raises(exc):
            await register_user_use_case(username, email, password, _IP)

        assert uow.entered_count == 0
