from datetime import datetime
from typing import final

from sqlalchemy import BigInteger, DateTime, Identity, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.value_objects.email import Email
from app.domain.value_objects.username import Username
from app.infrastructure.db.base import Base


# Имя частичного уникального индекса для email, уникальность только среди неудаленных пользователей.
UQ_INDEX_USERS_ACTIVE_EMAIL = "uq_users_active_email"


@final
class UserModel(Base):
    """
    ORM-модель таблицы users.

    Описание полей модели в доменной сущности User.
    """

    __tablename__ = "users"

    # Частично уникальный индекс для email, уникальность только среди неудаленных пользователей.
    #
    # Не используется UNIQUE CONSTRAINT, так как он всегда применяется ко всем записям таблицы,
    # в PostgreSQL его нельзя назначить с условием только для части строк.
    #
    # Поэтому используется частично уникальный индекс UNIQUE INDEX, который позволяет добавить
    # условие фильтрации WHERE для частичного ограничения уникальности.
    #
    # При использовании UNIQUE CONSTRAINT (если бы записи удалялись из БД и не было бы условия):
    # UniqueConstraint("email", name=UQ_USERS_EMAIL)
    __table_args__ = (
        Index(
            UQ_INDEX_USERS_ACTIVE_EMAIL,
            "email",
            unique=True,
            postgresql_where=text("is_deleted = false"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    username: Mapped[str] = mapped_column(String(Username.MAX_LENGTH))
    email: Mapped[str] = mapped_column(String(Email.MAX_LENGTH))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    registered_ip: Mapped[str] = mapped_column(String(45))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_ip: Mapped[str | None] = mapped_column(String(45))
    is_deleted: Mapped[bool] = mapped_column(server_default=text("false"))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
