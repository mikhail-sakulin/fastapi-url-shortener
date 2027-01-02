from collections.abc import Callable
from datetime import timedelta

import pytest

from app.application.interfaces.uow import UnitOfWorkProtocol
from app.application.services.max_id_tracker import MaxIdTracker
from app.application.use_cases.change_password import ChangePasswordUseCase
from app.application.use_cases.create_short_url import CreateShortUrlUseCase
from app.application.use_cases.flush_clicks import FlushClicksUseCase
from app.application.use_cases.get_current_user import GetCurrentUserUseCase
from app.application.use_cases.login_user import LoginUserUseCase
from app.application.use_cases.logout_user import LogoutUserUseCase
from app.application.use_cases.refresh_tokens import RefreshTokensUseCase
from app.application.use_cases.register_user import RegisterUserUseCase
from app.application.use_cases.resolve_short_url import ResolveShortUrlUseCase
from app.domain.services.slug_codec import SlugCodec
from tests.fakes import (
    BLOCKED_PASSWORDS,
    DUMMY_PASSWORD_HASH,
    FakeClickCounter,
    FakePasswordBlocklist,
    FakePasswordHasher,
    FakePendingClicksStore,
    FakeShortUrlCache,
    FakeTokenService,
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
def token_service() -> FakeTokenService:
    return FakeTokenService()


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


@pytest.fixture
def login_user_use_case(
    uow: FakeUnitOfWork, password_hasher: FakePasswordHasher, token_service: FakeTokenService
) -> LoginUserUseCase:
    """Use case входа на fake-зависимостях."""
    return LoginUserUseCase(
        uow=uow,
        password_hasher=password_hasher,
        token_service=token_service,
        refresh_ttl=timedelta(days=14),
        dummy_password_hash=DUMMY_PASSWORD_HASH,
    )


@pytest.fixture
def refresh_tokens_use_case(
    uow: FakeUnitOfWork, token_service: FakeTokenService
) -> RefreshTokensUseCase:
    """Use case обновления access и refresh токенов на fake-зависимостях."""
    return RefreshTokensUseCase(
        uow=uow, token_service=token_service, refresh_ttl=timedelta(days=14)
    )


@pytest.fixture
def logout_user_use_case(uow: FakeUnitOfWork, token_service: FakeTokenService) -> LogoutUserUseCase:
    """Use case выхода на fake-зависимостях."""
    return LogoutUserUseCase(uow=uow, token_service=token_service)


@pytest.fixture
def get_current_user_use_case(
    uow: FakeUnitOfWork, token_service: FakeTokenService
) -> GetCurrentUserUseCase:
    """Use case получения текущего пользователя на fake-зависимостях."""
    return GetCurrentUserUseCase(uow=uow, token_service=token_service)


@pytest.fixture
def change_password_use_case(
    uow: FakeUnitOfWork, password_hasher: FakePasswordHasher
) -> ChangePasswordUseCase:
    """Use case смены пароля на fake-зависимостях."""
    return ChangePasswordUseCase(
        uow=uow,
        password_hasher=password_hasher,
        password_blocklist=FakePasswordBlocklist({*BLOCKED_PASSWORDS}),
    )
