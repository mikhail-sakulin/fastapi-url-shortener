from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import final

from app.domain.value_objects.email import Email
from app.domain.value_objects.username import Username


def _datetime_now() -> datetime:
    return datetime.now(UTC)


@final
@dataclass(slots=True, kw_only=True)
class User:
    """
    Пользователь.

    Поля экземпляров:
        id: int | None - id записи в БД (None до сохранения)
        username: Username - имя пользователя
        email: Email - email, используется для входа
        password_hash: str - хеш пароля
        created_at: datetime - время регистрации
        registered_ip: str - IP-адрес клиента при регистрации
        last_login_at: datetime | None - время последнего входа
        last_login_ip: str | None - IP-адрес последнего входа
        is_deleted: bool - флаг удаления пользователя, запись не удаляется из БД
        deleted_at: datetime | None - время удаления
    """

    id: int | None = None
    username: Username
    email: Email
    password_hash: str = field(repr=False)
    created_at: datetime = field(default_factory=_datetime_now)
    registered_ip: str
    last_login_at: datetime | None = None
    last_login_ip: str | None = None
    is_deleted: bool = False
    deleted_at: datetime | None = None

    def record_login(self, ip: str) -> None:
        """Задает время и IP-адрес последнего входа."""
        self.last_login_at = datetime.now(UTC)
        self.last_login_ip = ip

    def get_required_id(self) -> int:
        """
        Возвращает id сохраненного пользователя.

        Raises:
            RuntimeError: вызывается, если пользователь еще не сохранен в БД
        """
        if self.id is None:
            # Если нет id у прочитанного из БД пользователя, то это ошибка в коде - 500 ответ
            raise RuntimeError("У пользователя нет id")
        return self.id
