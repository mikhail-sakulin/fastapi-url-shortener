from typing import final

from pydantic import Field, SecretStr
from sqlalchemy import URL

from app.config.base import EnvSettings


@final
class DatabaseSettings(EnvSettings):
    """
    Настройки подключения к БД PostgreSQL.
    """

    # При validation_alias значение переменной окружения ищется только по алиасу
    user: str = Field(validation_alias="POSTGRES_USER")
    password: SecretStr = Field(validation_alias="POSTGRES_PASSWORD")
    db: str = Field(validation_alias="POSTGRES_DB")
    host: str = Field(default="localhost", validation_alias="POSTGRES_HOST")
    port: int = Field(default=5432, validation_alias="POSTGRES_PORT")

    @property
    def url(self) -> URL:
        """URL подключения к PostgreSQL через asyncpg."""
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.user,
            password=self.password.get_secret_value(),
            host=self.host,
            port=self.port,
            database=self.db,
        )
