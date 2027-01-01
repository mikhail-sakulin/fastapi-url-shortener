from typing import Literal, final

from pydantic import BaseModel, Field, SecretStr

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


@final
class RegisterUserRequest(BaseModel):
    """Данные для регистрации пользователей."""

    username: str = Field(title="Имя пользователя", examples=["new_user"])
    email: str = Field(title="Email", examples=["user@example.com"])
    password: SecretStr = Field(title="Пароль", examples=["strong-pass"])


@final
class RegisterUserResponse(BaseModel):
    """Данные пользователя в ответе после регистрации."""

    id: int
    username: str
    email: str


@final
class LoginUserRequest(BaseModel):
    """Данные для входа пользователя."""

    email: str = Field(title="Email", examples=["user@example.com"])
    password: SecretStr = Field(title="Пароль", examples=["strong-pass"])


@final
class TokenResponse(BaseModel):
    """Access-токен. Refresh-токен передается только в cookie."""

    access_token: str = Field(title="Access-токен")
    # Literal["bearer"] - разрешено только значение "bearer"
    token_type: Literal["bearer"] = Field(default="bearer", title="Тип токена")
