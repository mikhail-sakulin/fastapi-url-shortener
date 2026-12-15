import pytest

from app.application.use_cases.create_short_url import CreateShortUrlUseCase
from app.application.use_cases.resolve_short_url import ResolveShortUrlUseCase
from app.domain.services.slug_codec import SlugCodec
from tests.fakes import FakeShortUrlCache, FakeUnitOfWork


@pytest.fixture
def uow() -> FakeUnitOfWork:
    """Возвращает fake Unit of Work, реализующий UnitOfWorkProtocol."""
    return FakeUnitOfWork()


@pytest.fixture
def cache() -> FakeShortUrlCache:
    """Возвращает fake кеш, реализующий ShortUrlCacheProtocol."""
    return FakeShortUrlCache()


@pytest.fixture
def create_short_url_use_case(uow: FakeUnitOfWork, slug_codec: SlugCodec) -> CreateShortUrlUseCase:
    """Use case создания short URL на fake-зависимостях."""
    return CreateShortUrlUseCase(uow=uow, slug_codec=slug_codec)


@pytest.fixture
def resolve_short_url_use_case(
    uow: FakeUnitOfWork, slug_codec: SlugCodec, cache: FakeShortUrlCache
) -> ResolveShortUrlUseCase:
    """Use case получения original URL на fake-зависимостях."""
    return ResolveShortUrlUseCase(uow=uow, slug_codec=slug_codec, cache=cache)
