from dataclasses import dataclass
from typing import final

from app.application.interfaces.uow import UnitOfWorkProtocol
from app.domain.entities.short_url import ShortUrl
from app.domain.services.slug_codec import SlugCodec
from app.domain.value_objects.original_url import OriginalUrl
from app.domain.value_objects.slug import Slug


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateShortUrlUseCase:
    """
    Use case: создание short URL.

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
        slug_codec: SlugCodec - доменный сервис преобразования id <-> slug
    """

    uow: UnitOfWorkProtocol
    slug_codec: SlugCodec

    async def __call__(self, raw_original_url: str, client_ip: str) -> Slug:
        """
        Создает short URL и возвращает его slug.

        Raises:
            InvalidOriginalUrlError: если original_url невалиден.
            IdOutOfRangeError: если id записи вышел за диапазон кодирования.
        """
        # ShortUrl - entity, OriginalUrl - value object.
        # Валидация raw_original_url
        original_url = OriginalUrl(raw_original_url)
        short_url = ShortUrl(original_url=original_url, state_ip=client_ip)

        async with self.uow:
            # БД присваивает id, из которого вычисляется slug.
            new_id = await self.uow.short_urls.add(short_url)

            slug = self.slug_codec.encode(new_id)

            await self.uow.commit()

        return slug
