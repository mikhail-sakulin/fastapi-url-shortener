from typing import Annotated

from fastapi import Depends, Request

from app.application.interfaces.cache import ShortUrlCacheProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol
from app.application.use_cases.create_short_url import CreateShortUrlUseCase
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


def get_create_short_url_use_case(
    uow: Annotated[UnitOfWorkProtocol, Depends(get_uow)],
    slug_codec: Annotated[SlugCodec, Depends(get_slug_codec)],
) -> CreateShortUrlUseCase:
    """Возвращает use case создания ссылки."""
    return CreateShortUrlUseCase(uow=uow, slug_codec=slug_codec)


def get_resolve_short_url_use_case(
    uow: Annotated[UnitOfWorkProtocol, Depends(get_uow)],
    slug_codec: Annotated[SlugCodec, Depends(get_slug_codec)],
    cache: Annotated[ShortUrlCacheProtocol, Depends(get_short_url_cache)],
) -> ResolveShortUrlUseCase:
    """Возвращает use case получения original URL по slug."""
    return ResolveShortUrlUseCase(uow=uow, slug_codec=slug_codec, cache=cache)
