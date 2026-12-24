from datetime import datetime
from typing import final

from sqlalchemy import BigInteger, DateTime, Identity, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.value_objects.original_url import OriginalUrl
from app.infrastructure.db.base import Base


@final
class ShortUrlModel(Base):
    """
    ORM-модель таблицы short_urls. Slug не хранится, он вычисляется по id.

    Описание полей модели в доменной сущности ShortUrl.
    """

    __tablename__ = "short_urls"

    # id BIGINT ... IDENTITY ... вместо id BIGSERIAL ... (был бы по умолчанию от алхимии при
    # int и primary_key=True). При IDENTITY счетчик является частью самой колонки.
    #
    # При Identity(always=True) (id BIGINT GENERATED ALWAYS AS IDENTITY NOT NULL) нельзя передавать
    # id при создании записи.
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    original_url: Mapped[str] = mapped_column(String(OriginalUrl.MAX_LENGTH))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state_ip: Mapped[str] = mapped_column(String(45))
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # server_default принимает только строку или SQL-конструкцию.
    # text() - функция-обёртка, которая превращает python строку в объект сырого SQL-кода,
    # server_default="0" передастся в PostgreSQL как DEFAULT '0', с server_default=text("0") - как
    # DEFAULT 0.
    clicks_count: Mapped[int] = mapped_column(BigInteger, server_default=text("0"))
