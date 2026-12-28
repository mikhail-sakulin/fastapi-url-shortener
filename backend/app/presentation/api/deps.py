from typing import Annotated

from fastapi import Depends, Request

from app.application.interfaces.cache import ShortUrlCacheProtocol
from app.application.interfaces.click_counter import ClickCounterProtocol
from app.application.interfaces.password_blocklist import PasswordBlocklistProtocol
from app.application.interfaces.password_hasher import PasswordHasherProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol
from app.application.services.max_id_tracker import MaxIdTracker
from app.application.use_cases.create_short_url import CreateShortUrlUseCase
from app.application.use_cases.register_user import RegisterUserUseCase
from app.application.use_cases.resolve_short_url import ResolveShortUrlUseCase
from app.domain.services.slug_codec import SlugCodec
from app.infrastructure.db.uow import SqlAlchemyUnitOfWork


def get_uow(request: Request) -> UnitOfWorkProtocol:
    """Создает Unit of Work для одного запроса."""
    return SqlAlchemyUnitOfWork(request.app.state.session_factory)


def get_slug_codec(request: Request) -> SlugCodec:
    """Возвращает SlugCodec."""
    slug_codec: SlugCodec = request.app.state.slug_codec
    return slug_codec


def get_client_ip(request: Request) -> str:
    """Возвращает IP клиента."""
    return request.client.host if request.client else "None"


def get_short_url_cache(request: Request) -> ShortUrlCacheProtocol:
    """Возвращает кеш short URL, созданный в lifespan."""
    cache: ShortUrlCacheProtocol = request.app.state.short_url_cache
    return cache


def get_max_id_tracker(request: Request) -> MaxIdTracker:
    """Возвращает трекер max id short URL, созданный в lifespan."""
    max_id_tracker: MaxIdTracker = request.app.state.max_id_tracker
    return max_id_tracker


def get_click_counter(request: Request) -> ClickCounterProtocol:
    """Возвращает объект-счетчик переходов, созданный в lifespan."""
    click_counter: ClickCounterProtocol = request.app.state.click_counter
    return click_counter


def get_password_hasher(request: Request) -> PasswordHasherProtocol:
    """Возвращает хешер паролей, созданный в lifespan."""
    password_hasher: PasswordHasherProtocol = request.app.state.password_hasher
    return password_hasher


def get_password_blocklist(request: Request) -> PasswordBlocklistProtocol:
    """Возвращает список запрещенных (распространенных) паролей, созданный в lifespan."""
    password_blocklist: PasswordBlocklistProtocol = request.app.state.password_blocklist
    return password_blocklist


def get_create_short_url_use_case(
    uow: Annotated[UnitOfWorkProtocol, Depends(get_uow)],
    slug_codec: Annotated[SlugCodec, Depends(get_slug_codec)],
    max_id_tracker: Annotated[MaxIdTracker, Depends(get_max_id_tracker)],
) -> CreateShortUrlUseCase:
    """Возвращает use case создания ссылки."""
    return CreateShortUrlUseCase(uow=uow, slug_codec=slug_codec, max_id_tracker=max_id_tracker)


def get_resolve_short_url_use_case(
    uow: Annotated[UnitOfWorkProtocol, Depends(get_uow)],
    slug_codec: Annotated[SlugCodec, Depends(get_slug_codec)],
    cache: Annotated[ShortUrlCacheProtocol, Depends(get_short_url_cache)],
    max_id_tracker: Annotated[MaxIdTracker, Depends(get_max_id_tracker)],
    click_counter: Annotated[ClickCounterProtocol, Depends(get_click_counter)],
) -> ResolveShortUrlUseCase:
    """Возвращает use case получения original URL по slug."""
    return ResolveShortUrlUseCase(
        uow=uow,
        slug_codec=slug_codec,
        cache=cache,
        max_id_tracker=max_id_tracker,
        click_counter=click_counter,
    )


def get_register_user_use_case(
    uow: Annotated[UnitOfWorkProtocol, Depends(get_uow)],
    password_hasher: Annotated[PasswordHasherProtocol, Depends(get_password_hasher)],
    password_blocklist: Annotated[PasswordBlocklistProtocol, Depends(get_password_blocklist)],
) -> RegisterUserUseCase:
    """Возвращает use case регистрации пользователя."""
    return RegisterUserUseCase(
        uow=uow, password_hasher=password_hasher, password_blocklist=password_blocklist
    )
