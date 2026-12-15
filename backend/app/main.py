from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, status

from app.config import get_settings
from app.domain.services.slug_codec import SlugCodec
from app.infrastructure.db.session import create_app_async_engine, create_session_factory
from app.infrastructure.redis.cache import RedisShortUrlCache
from app.infrastructure.redis.client import create_redis_client
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.openapi import (
    API_DESCRIPTION,
    API_SUMMARY,
    API_TAGS,
    API_VERSION,
    INTERNAL_ERROR_RESPONSE,
    generate_operation_id,
)
from app.presentation.api.redirect import router as redirect_router
from app.presentation.api.v1.router import router as v1_router


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Создает ресурсы при запуске приложения и освобождает их при остановке."""
    settings = get_settings()

    engine = create_app_async_engine(settings.database.url)
    redis_client = create_redis_client(settings.redis)

    application.state.session_factory = create_session_factory(engine)
    application.state.short_url_cache = RedisShortUrlCache(redis_client)
    application.state.slug_codec = SlugCodec(settings.slug.secret_key.get_secret_value().encode())

    yield

    # Закрываются соединения пулов при остановке приложения.
    await redis_client.aclose()
    await engine.dispose()


def create_app() -> FastAPI:
    """Создает и настраивает приложение FastAPI."""
    application = FastAPI(
        title="URL Shortener",
        version=API_VERSION,
        summary=API_SUMMARY,
        description=API_DESCRIPTION,
        openapi_tags=API_TAGS,
        responses={status.HTTP_500_INTERNAL_SERVER_ERROR: INTERNAL_ERROR_RESPONSE},
        generate_unique_id_function=generate_operation_id,
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )
    application.include_router(v1_router)
    application.include_router(redirect_router)
    register_error_handlers(application)
    return application


app = create_app()
