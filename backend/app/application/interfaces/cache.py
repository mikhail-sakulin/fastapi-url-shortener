from typing import Protocol

from app.domain.value_objects.original_url import OriginalUrl


class ShortUrlCacheProtocol(Protocol):
    """
    Протокол кеша short URL.

    Кеш необязателен для работы приложения, при его недоступности он не используется и
    запросы отправляются сразу в БД.
    """

    async def get_original_url(self, short_url_id: int) -> OriginalUrl | None:
        """Возвращает original URL из кеша или None."""
        ...

    async def set_original_url(self, short_url_id: int, original_url: OriginalUrl) -> None:
        """Кладет original URL в кеш с TTL."""
        ...
