from datetime import datetime
from typing import final

from sqlalchemy import BigInteger, DateTime, Identity, String
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.value_objects.original_url import OriginalUrl
from app.infrastructure.db.base import Base


@final
class ShortUrlModel(Base):
    """
    ORM-модель таблицы short_urls. Slug не хранится, он вычисляется по id.

    Поля экземпляров:
        id: int - первичный ключ
        original_url: str - исходный URL для редиректа
        created_at: datetime - время создания ссылки
        state_ip: str - IP-адрес клиента при создании (или изменении состояния) ссылки
        last_accessed_at: datetime | None - время последнего перехода по ссылке
    """

    __tablename__ = "short_urls"

    # id BIGINT ... IDENTITY ... вместо id BIGSERIAL ... (был бы по умолчанию от алхимии при
    # int и primary_key=True). При IDENTITY счетчик является частью самой колонки.
    # При Identity(always=True) (id BIGINT GENERATED ALWAYS AS IDENTITY NOT NULL) нельзя передавать
    # id при создании записи.
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    original_url: Mapped[str] = mapped_column(String(OriginalUrl.MAX_LENGTH))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state_ip: Mapped[str] = mapped_column(String(45))
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
