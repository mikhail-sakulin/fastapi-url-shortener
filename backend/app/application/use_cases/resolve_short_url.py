from dataclasses import dataclass
from typing import final

from app.application.exceptions import ShortUrlNotFoundError
from app.application.interfaces.cache import ShortUrlCacheProtocol
from app.application.interfaces.click_counter import ClickCounterProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol
from app.application.services.max_id_tracker import MaxIdTracker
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
        cache: ShortUrlCacheProtocol - кеш original URL по id
        max_id_tracker: MaxIdTracker - фильтр заведомо несуществующих id
        click_counter: ClickCounterProtocol - счетчик переходов
    """

    uow: UnitOfWorkProtocol
    slug_codec: SlugCodec
    cache: ShortUrlCacheProtocol
    max_id_tracker: MaxIdTracker
    click_counter: ClickCounterProtocol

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

        # Заведомо несуществующий id отсеивается без обращения к кешу и БД
        if not self.max_id_tracker.can_exist(short_url_id):
            raise ShortUrlNotFoundError("short URL не найден")

        # Кеш не вызывает исключений, отсутствие кеша или ошибка Redis вернут None
        cached_original_url = await self.cache.get_original_url(short_url_id)
        if cached_original_url is not None:
            # Подсчет клика в кеше
            await self.click_counter.increment(short_url_id)

            return cached_original_url

        async with self.uow:
            # При SELECT коммит await self.uow.commit() не нужен,
            # транзакция завершится rollback-ом.
            # short_url - доменный объект, экземпляр ShortUrl
            short_url = await self.uow.short_urls.get_by_id(short_url_id)

        if short_url is None:
            raise ShortUrlNotFoundError("short URL не найден")

        # Запись original URL в кеш
        await self.cache.set_original_url(short_url_id, short_url.original_url)
        # Подсчет клика в кеше
        await self.click_counter.increment(short_url_id)

        return short_url.original_url
