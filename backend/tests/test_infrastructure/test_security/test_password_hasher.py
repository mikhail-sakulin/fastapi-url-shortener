import pytest

from app.infrastructure.security.password_hasher import Argon2PasswordHasher


@pytest.fixture
def hasher() -> Argon2PasswordHasher:
    return Argon2PasswordHasher()


class TestArgon2PasswordHasher:
    async def test_verify_correct_password(self, hasher: Argon2PasswordHasher) -> None:
        """Хеширует пароль алгоритмом Argon2id и выполняет корректную проверку верного пароля."""
        password = "new_password"
        password_hash = await hasher.hash(password)

        assert password_hash.startswith("$argon2id$")
        assert await hasher.verify_and_update(password, password_hash) == (True, None)

    async def test_reject_wrong_password(self, hasher: Argon2PasswordHasher) -> None:
        """Отклоняет неверный пароль при сравнении с сохранённым хешем."""
        password_hash = await hasher.hash("new_password")

        is_valid, _ = await hasher.verify_and_update("wrong-pass", password_hash)

        assert not is_valid

    async def test_create_different_hashes_for_same_password(
        self, hasher: Argon2PasswordHasher
    ) -> None:
        """Из-за случайной соли несколько разных хешей одного пароля не совпадают."""
        password = "new_password"
        assert await hasher.hash(password) != await hasher.hash(password)
