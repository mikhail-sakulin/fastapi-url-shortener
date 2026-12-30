from typing import final

from pydantic import Field, SecretStr

from app.config.base import EnvSettings


@final
class JwtSettings(EnvSettings):
    """
    Настройки JWT.
    """

    # Для HS256 ключ должен быть не короче 32 байт, иначе PyJWT выдаст предупреждение, так как
    # алгоритм подписи HS256 выдает хеш 256 бит (32 байта), а по стандарту безопасности
    # секретный ключ должен быть не короче размера хэша, иначе подпись становится уязвимой для
    # подбора.
    #
    # HS256 (HMAC с SHA-256): HMAC - способ смешивания секретного ключа с данными JWT-токена,
    # SHA-256 - хеш-функция с длиной результата 256 бит.
    secret_key: SecretStr = Field(validation_alias="JWT_SECRET_KEY", min_length=32)
    access_ttl_seconds: int = Field(
        default=15 * 60, validation_alias="JWT_ACCESS_TTL_SECONDS", gt=0
    )
    refresh_ttl_seconds: int = Field(
        default=14 * 24 * 60 * 60, validation_alias="JWT_REFRESH_TTL_SECONDS", gt=0
    )
