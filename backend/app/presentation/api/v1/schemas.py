from typing import final

from pydantic import BaseModel, Field

from app.domain.value_objects.original_url import OriginalUrl
from app.domain.value_objects.slug import Slug


@final
class CreateShortUrlRequest(BaseModel):
    """Данные для создания short URL."""

    original_url: str = Field(
        title="Исходный URL, куда будет выполняться редирект",
        description=(
            "Адрес, на который будет редиректить short URL. Допускаются только схемы "
            f"http и https, длина не более {OriginalUrl.MAX_LENGTH} символов."
        ),
        examples=["https://example.com/articles/?page=2&sort=asc"],
    )


@final
class CreateShortUrlResponse(BaseModel):
    """Данные созданной short URL."""

    slug: str = Field(
        title="Slug от short URL",
        description=(
            f"Идентификатор short URL: {Slug.LENGTH} символов, латинские буквы и цифры. "
            "Адрес short URL: `https://<хост>/<slug>`."
        ),
        examples=["aB3x9Z"],
    )
