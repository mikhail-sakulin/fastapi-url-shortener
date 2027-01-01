from functools import lru_cache
from typing import final

from pydantic import BaseModel, Field

from app.config.cookie import CookieSettings
from app.config.database import DatabaseSettings
from app.config.jwt import JwtSettings
from app.config.redis import RedisSettings
from app.config.slug import SlugSettings


@final
class Settings(BaseModel):
    """Общие настройки приложения."""

    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    slug: SlugSettings = Field(default_factory=SlugSettings)
    jwt: JwtSettings = Field(default_factory=JwtSettings)
    cookie: CookieSettings = Field(default_factory=CookieSettings)


@lru_cache
def get_settings() -> Settings:
    """Возвращает экземпляр настроек."""
    return Settings()
