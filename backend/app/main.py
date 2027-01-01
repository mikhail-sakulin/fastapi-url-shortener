import asyncio
import contextlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Final

from fastapi import FastAPI, status

from app.application.services.max_id_tracker import MaxIdTracker
from app.config import get_settings
from app.domain.services.slug_codec import SlugCodec
from app.infrastructure.background import run_periodically
from app.infrastructure.db.session import create_app_async_engine, create_session_factory
from app.infrastructure.db.uow import SqlAlchemyUnitOfWork
from app.infrastructure.redis.cache import RedisShortUrlCache
from app.infrastructure.redis.click_counter import RedisClickCounter
from app.infrastructure.redis.client import create_redis_client
from app.infrastructure.security.password_blocklist import FilePasswordBlocklist
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from app.infrastructure.security.token_service import JwtTokenService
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


# Как часто обновляется max_id short URL в памяти процесса
MAX_ID_REFRESH_INTERVAL_SECONDS: Final[int] = 30


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Создает ресурсы при запуске приложения и освобождает их при остановке."""
    settings = get_settings()

    engine = create_app_async_engine(settings.database.url)
    redis_client = create_redis_client(settings.redis)
    session_factory = create_session_factory(engine)
    max_id_tracker = MaxIdTracker(uow_factory=lambda: SqlAlchemyUnitOfWork(session_factory))
    password_hasher = Argon2PasswordHasher()

    application.state.session_factory = session_factory
    application.state.short_url_cache = RedisShortUrlCache(redis_client)
    application.state.slug_codec = SlugCodec(settings.slug.secret_key.get_secret_value().encode())
    application.state.max_id_tracker = max_id_tracker
    application.state.click_counter = RedisClickCounter(redis_client)
    application.state.password_hasher = password_hasher
    # Фиктивный хеш для логина с неизвестным email для одинакового времени ответа (сокрытие
    # от клиента, зарегистрирован email или нет).
    application.state.dummy_password_hash = await password_hasher.hash("dummy-password")
    application.state.password_blocklist = FilePasswordBlocklist()
    application.state.token_service = JwtTokenService(
        settings.jwt.secret_key.get_secret_value(),
        access_ttl_seconds=settings.jwt.access_ttl_seconds,
        refresh_ttl_seconds=settings.jwt.refresh_ttl_seconds,
    )
    application.state.refresh_ttl = timedelta(seconds=settings.jwt.refresh_ttl_seconds)
    application.state.cookie_secure = settings.cookie.secure

    refresh_max_id_task = asyncio.create_task(
        run_periodically(
            max_id_tracker.refresh, MAX_ID_REFRESH_INTERVAL_SECONDS, name="max_id_refresh"
        )
    )

    yield

    # Фоновая задача использует БД, поэтому она останавливается перед закрытием пула соединений с БД
    # .cancel() отправляет команду остановки таски, но не ждет остановки задачи.
    #
    # Метод .cancel() ставит внутри задачи пометку: при следующем await в таске вызвать
    # исключение asyncio.CancelledError.
    refresh_max_id_task.cancel()

    # Ожидание завершение таски. .suppress() ловит и игнорирует указанные исключения. Аналог:
    #
    # try:
    #     await refresh_max_id_task
    # except asyncio.CancelledError:
    #     pass
    #
    with contextlib.suppress(asyncio.CancelledError):
        await refresh_max_id_task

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
