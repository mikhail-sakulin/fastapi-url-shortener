from typing import final

from pydantic import Field, SecretStr

from app.config.base import EnvSettings


@final
class SlugSettings(EnvSettings):
    """
    Настройка генерации slug.
    """

    secret_key: SecretStr = Field(validation_alias="SLUG_SECRET_KEY", min_length=16)
