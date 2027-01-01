from typing import final

from pydantic import Field

from app.config.base import EnvSettings


@final
class CookieSettings(EnvSettings):
    """
    Настройки cookie с refresh-токеном.
    """

    # При secure=True браузер передает куку только по HTTPS. Задается по умолчанию True для
    # безопасности, при HTTP отключается явно в .env-файле.
    secure: bool = Field(default=True, validation_alias="COOKIE_SECURE")
