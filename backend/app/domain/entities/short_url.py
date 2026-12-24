from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import final

from app.domain.value_objects.original_url import OriginalUrl


def _datetime_now() -> datetime:
    return datetime.now(UTC)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ShortUrl:
    """
    Short URL. Slug не хранится в БД, а вычисляется по "id".

    Поля экземпляров:
        id: int | None - id записи в БД (None до сохранения)
        original_url: OriginalUrl - исходный URL для редиректа
        created_at: datetime - время создания ссылки
        state_ip: str - IP-адрес клиента при создании (или изменении состояния) ссылки
        last_accessed_at: datetime | None - время последнего перехода по ссылке
        clicks_count: int - число переходов по ссылке
    """

    id: int | None = None
    original_url: OriginalUrl
    created_at: datetime = field(default_factory=_datetime_now)
    state_ip: str
    last_accessed_at: datetime | None = None
    clicks_count: int = 0
