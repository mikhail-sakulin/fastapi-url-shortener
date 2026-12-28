from collections.abc import Callable

import pytest

from app.application.interfaces.uow import UnitOfWorkProtocol
from app.application.services.max_id_tracker import MaxIdTracker
from app.application.use_cases.create_short_url import CreateShortUrlUseCase
from app.application.use_cases.flush_clicks import FlushClicksUseCase
from app.application.use_cases.register_user import RegisterUserUseCase
from app.application.use_cases.resolve_short_url import ResolveShortUrlUseCase
from app.domain.services.slug_codec import SlugCodec
from tests.fakes import (
    BLOCKED_PASSWORDS,
    FakeClickCounter,
    FakePasswordBlocklist,
    FakePasswordHasher,
    FakePendingClicksStore,
    FakeShortUrlCache,
    FakeUnitOfWork,
)


@pytest.fixture
def uow() -> FakeUnitOfWork:
    """Возвращает fake Unit of Work, реализующий UnitOfWorkProtocol."""
    return FakeUnitOfWork()


@pytest.fixture
def cache() -> FakeShortUrlCache:
    """Возвращает fake кеш, реализующий ShortUrlCacheProtocol."""
    return FakeShortUrlCache()


@pytest.fixture
def uow_factory(uow: FakeUnitOfWork) -> Callable[[], UnitOfWorkProtocol]:
    """
    Фабрика uow.

    В рамках каждого теста экземпляр MaxIdTracker не используется конкурентно
    несколькими тасками подряд, в рамках каждого теста вызовы последовательные,
    поэтому фабрика возвращает один uow.
    """
    return lambda: uow


@pytest.fixture
def max_id_tracker(uow_factory: Callable[[], UnitOfWorkProtocol]) -> MaxIdTracker:
    """Трекер max id для тестов."""
    return MaxIdTracker(uow_factory=uow_factory)


@pytest.fixture
def click_counter() -> FakeClickCounter:
    """Возвращает fake счетчик кликов, реализующий ClickCounterProtocol."""
    return FakeClickCounter()


@pytest.fixture
def pending_clicks() -> FakePendingClicksStore:
    """Возвращает fake хранилище накопленных кликов, реализующее PendingClicksStoreProtocol."""
    return FakePendingClicksStore()


@pytest.fixture
def password_hasher() -> FakePasswordHasher:
    return FakePasswordHasher()


@pytest.fixture
def create_short_url_use_case(
    uow: FakeUnitOfWork, slug_codec: SlugCodec, max_id_tracker: MaxIdTracker
) -> CreateShortUrlUseCase:
    """Use case создания short URL на fake-зависимостях."""
    return CreateShortUrlUseCase(uow=uow, slug_codec=slug_codec, max_id_tracker=max_id_tracker)


@pytest.fixture
def resolve_short_url_use_case(
    uow: FakeUnitOfWork,
    slug_codec: SlugCodec,
    cache: FakeShortUrlCache,
    max_id_tracker: MaxIdTracker,
    click_counter: FakeClickCounter,
) -> ResolveShortUrlUseCase:
    """Use case получения original URL на fake-зависимостях."""
    return ResolveShortUrlUseCase(
        uow=uow,
        slug_codec=slug_codec,
        cache=cache,
        max_id_tracker=max_id_tracker,
        click_counter=click_counter,
    )


@pytest.fixture
def flush_clicks_use_case(
    uow: FakeUnitOfWork, pending_clicks: FakePendingClicksStore
) -> FlushClicksUseCase:
    """Use case переноса кликов из хранилища в БД на fake-зависимостях."""
    return FlushClicksUseCase(uow=uow, pending_clicks=pending_clicks)


@pytest.fixture
def register_user_use_case(uow: FakeUnitOfWork) -> RegisterUserUseCase:
    """Use case регистрации на fake-зависимостях."""
    return RegisterUserUseCase(
        uow=uow,
        password_hasher=FakePasswordHasher(),
        password_blocklist=FakePasswordBlocklist({*BLOCKED_PASSWORDS}),
    )
