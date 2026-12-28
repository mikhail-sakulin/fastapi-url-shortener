import pytest

from app.domain.exceptions import InvalidEmailError, InvalidPasswordError, InvalidUsernameError
from app.domain.value_objects.email import Email
from app.domain.value_objects.password import Password
from app.domain.value_objects.username import Username


class TestEmail:
    def test_normalize_to_lower_case(self) -> None:
        assert Email("User@Example.COM").value == "user@example.com"

    @pytest.mark.parametrize("value", ["", "user", "user@", "@example.com", "us er@example.com"])
    def test_reject_invalid_email(self, value: str) -> None:
        with pytest.raises(InvalidEmailError):
            Email(value)


class TestUsername:
    @pytest.mark.parametrize(
        "value", ["a" * Username.MIN_LENGTH, "User_1", "User", "a" * Username.MAX_LENGTH]
    )
    def test_accept_valid_username(self, value: str) -> None:
        assert Username(value).value == value

    @pytest.mark.parametrize(
        "value",
        [
            "a" * (Username.MIN_LENGTH - 1),
            "a" * (Username.MAX_LENGTH + 1),
            "user name",
            "user-name",
        ],
    )
    def test_reject_invalid_username(self, value: str) -> None:
        with pytest.raises(InvalidUsernameError):
            Username(value)


class TestPassword:
    @pytest.mark.parametrize(
        "value", ["a" * Password.MIN_LENGTH, "a" * Password.MAX_LENGTH, "1" * Password.MIN_LENGTH]
    )
    def test_reject_invalid_password(self, value: str) -> None:
        with pytest.raises(InvalidPasswordError):
            Password(value)
