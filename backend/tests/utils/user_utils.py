from typing import Final

from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.username import Username
from tests.fakes import FakePasswordHasher, FakeUnitOfWork


EMAIL: Final[str] = "user@example.com"
PASSWORD: Final[str] = "strong-pass1"
PASSWORD_HASH: Final[str] = f"{FakePasswordHasher.HASH_PREFIX}{PASSWORD}"
IP: Final[str] = "203.0.113.1"


async def add_user(
    uow: FakeUnitOfWork, password_hash: str = PASSWORD_HASH, is_deleted: bool = False
) -> int:
    """Создает закоммиченного пользователя через fake uow и возвращает его id."""
    user = User(
        username=Username("new_user"),
        email=Email(EMAIL),
        password_hash=password_hash,
        registered_ip=IP,
        is_deleted=is_deleted,
    )

    async with uow:
        user_id = await uow.users.add(user)
        await uow.commit()

    return user_id
