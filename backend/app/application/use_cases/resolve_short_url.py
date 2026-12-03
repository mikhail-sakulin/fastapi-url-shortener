from dataclasses import dataclass
from typing import final

from app.application.exceptions import ShortUrlNotFoundError
from app.application.interfaces.uow import UnitOfWorkProtocol
from app.domain.services.slug_codec import SlugCodec
from app.domain.value_objects.original_url import OriginalUrl
from app.domain.value_objects.slug import Slug


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ResolveShortUrlUseCase:
    """
    Use case: получение original URL по slug для редиректа.

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
        slug_codec: SlugCodec - доменный сервис преобразования id <-> slug
    """

    uow: UnitOfWorkProtocol
    slug_codec: SlugCodec

    async def __call__(self, raw_slug: str) -> OriginalUrl:
        """
        Возвращает original URL, на который нужно сделать редирект.

        Raises:
            InvalidSlugError: если slug имеет неверный формат или не выдавался сервисом.
            ShortUrlNotFoundError: если записи с таким slug нет в БД.
        """
        # Валидация raw_slug при создании value object slug
        slug = Slug(raw_slug)

        short_url_id = self.slug_codec.decode(slug)

        async with self.uow:
            # При SELECT коммит await self.uow.commit() не нужен,
            # транзакция завершится rollback-ом.
            # short_url - доменный объект, экземпляр ShortUrl
            short_url = await self.uow.short_urls.get_by_id(short_url_id)

        if short_url is None:
            raise ShortUrlNotFoundError("short URL не найден")

        return short_url.original_url
