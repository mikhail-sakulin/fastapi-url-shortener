from functools import lru_cache
from typing import final

from pydantic import BaseModel, Field

from app.config.database import DatabaseSettings
from app.config.slug import SlugSettings


@final
class Settings(BaseModel):
    """Общие настройки приложения."""

    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    slug: SlugSettings = Field(default_factory=SlugSettings)


@lru_cache
def get_settings() -> Settings:
    """Возвращает экземпляр настроек."""
    return Settings()
