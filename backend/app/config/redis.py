from typing import final

from pydantic import Field, SecretStr

from app.config.base import EnvSettings


@final
class RedisSettings(EnvSettings):
    """
    Настройки подключения к Redis.
    """

    host: str = Field(default="localhost", validation_alias="REDIS_HOST")
    port: int = Field(default=6379, validation_alias="REDIS_PORT")
    password: SecretStr = Field(validation_alias="REDIS_PASSWORD")
    db: int = Field(default=0, validation_alias="REDIS_DB")
