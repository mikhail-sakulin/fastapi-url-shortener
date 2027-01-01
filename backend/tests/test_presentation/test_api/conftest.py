from collections.abc import AsyncIterator
from datetime import timedelta

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.interfaces.cache import ShortUrlCacheProtocol
from app.application.interfaces.click_counter import ClickCounterProtocol
from app.application.interfaces.token_service import TokenServiceProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol
from app.application.services.max_id_tracker import MaxIdTracker
from app.domain.services.slug_codec import SlugCodec
from app.infrastructure.db.uow import SqlAlchemyUnitOfWork
from app.infrastructure.redis.cache import RedisShortUrlCache
from app.infrastructure.redis.click_counter import RedisClickCounter
from app.infrastructure.security.token_service import JwtTokenService
from app.main import create_app
from app.presentation.api.deps import (
    get_click_counter,
    get_cookie_secure,
    get_dummy_password_hash,
    get_max_id_tracker,
    get_password_blocklist,
    get_password_hasher,
    get_refresh_ttl,
    get_short_url_cache,
    get_slug_codec,
    get_token_service,
    get_uow,
)
from tests.fakes import (
    BLOCKED_PASSWORDS,
    DUMMY_PASSWORD_HASH,
    FakePasswordBlocklist,
    FakePasswordHasher,
)


@pytest.fixture
def application(
    session_factory: async_sessionmaker[AsyncSession],
    slug_codec: SlugCodec,
    clean_redis_client: Redis,
    token_service: JwtTokenService,
) -> FastAPI:
    """
    Приложение с тестовой БД, изменения откатываются после каждого теста.

    Lifespan не запускается: он создал бы свои engine и клиент Redis, изменения через
    которые не откатываются после каждого теста. Вместо lifespan ресурсы задаются
    через подмену зависимостей.
    """
    application = create_app()

    def override_get_uow() -> UnitOfWorkProtocol:
        return SqlAlchemyUnitOfWork(session_factory)

    def override_get_slug_codec() -> SlugCodec:
        return slug_codec

    def override_get_short_url_cache() -> ShortUrlCacheProtocol:
        return RedisShortUrlCache(clean_redis_client)

    max_id_tracker = MaxIdTracker(
        uow_factory=lambda: SqlAlchemyUnitOfWork(session_factory=session_factory)
    )

    def override_get_max_id_tracker() -> MaxIdTracker:
        return max_id_tracker

    def override_get_click_counter() -> ClickCounterProtocol:
        return RedisClickCounter(clean_redis_client)

    def override_get_token_service() -> TokenServiceProtocol:
        return token_service

    application.dependency_overrides[get_uow] = override_get_uow
    application.dependency_overrides[get_slug_codec] = override_get_slug_codec
    application.dependency_overrides[get_short_url_cache] = override_get_short_url_cache
    application.dependency_overrides[get_max_id_tracker] = override_get_max_id_tracker
    application.dependency_overrides[get_click_counter] = override_get_click_counter
    application.dependency_overrides[get_password_hasher] = FakePasswordHasher
    application.dependency_overrides[get_password_blocklist] = lambda: FakePasswordBlocklist(
        set(BLOCKED_PASSWORDS)
    )
    application.dependency_overrides[get_token_service] = override_get_token_service
    application.dependency_overrides[get_dummy_password_hash] = lambda: DUMMY_PASSWORD_HASH
    application.dependency_overrides[get_refresh_ttl] = lambda: timedelta(days=14)
    application.dependency_overrides[get_cookie_secure] = lambda: True

    return application


@pytest.fixture
async def client(application: FastAPI) -> AsyncIterator[AsyncClient]:
    """HTTP-клиент, исключения приложения пробрасываются в тест."""
    # Запросы идут в приложение напрямую, без uvicorn и сетевого порта
    transport = ASGITransport(app=application)

    # base_url - условный адрес, чтобы в тестах писать только путь
    #
    # При использовании httpx.AsyncClient с ASGITransport новый поток и новый event loop не
    # создаются, приложение app обрабатывает запрос в том же event loop, что и код,
    # отправивший запрос app через клиент.
    #
    # Lifespan не запускается, он тестируется отдельно.
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client


@pytest.fixture
async def client_no_raise(application: FastAPI) -> AsyncIterator[AsyncClient]:
    """
    HTTP-клиент, исключение в тест не пробрасывается, а возвращается 500 ответ.

    Нужен для проверки обработчика Exception: после отправки 500 ответа Starlette заново вызывает
    исключение, при raise_app_exceptions=True ASGITransport пробросит его в тест.
    """
    transport = ASGITransport(app=application, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
