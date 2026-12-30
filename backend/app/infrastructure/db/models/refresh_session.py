from datetime import datetime
from typing import final
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.base import Base


@final
class RefreshSessionModel(Base):
    """
    ORM-модель таблицы refresh_sessions.

    Описание полей модели в доменной сущности RefreshSession.
    """

    __tablename__ = "refresh_sessions"

    # Используется UUID вместо int (BigInteger) для сокрытия количества сессий,
    # также позволяет создать id на уровне Python до создания записи в БД.
    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    current_jti: Mapped[UUID]
    ip: Mapped[str] = mapped_column(String(45))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_used_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
