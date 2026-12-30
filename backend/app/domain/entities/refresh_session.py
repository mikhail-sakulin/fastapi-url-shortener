from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import final
from uuid import UUID


def _datetime_now() -> datetime:
    return datetime.now(UTC)


@final
@dataclass(slots=True, kw_only=True)
class RefreshSession:
    """
    Сессия пользователя (refresh-сессия), создается при логине, обновляется каждый раз
    при обновлении access и refresh токенов (ротация).

    Поля экземпляров:
        id: UUID - id сессии (sid в refresh-токене)
        user_id: int - id пользователя
        current_jti: UUID - jti единственного действующего refresh-токена сессии
        ip: str - IP-адрес клиента при логине
        expires_at: datetime - время окончания сессии
        created_at: datetime - время логина
        last_used_at: datetime - время последнего обновления токенов
    """

    id: UUID
    user_id: int
    current_jti: UUID
    ip: str
    expires_at: datetime
    created_at: datetime = field(default_factory=_datetime_now)
    last_used_at: datetime = field(default_factory=_datetime_now)
