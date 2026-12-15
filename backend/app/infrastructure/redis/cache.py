import logging
from typing import Final, final

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.domain.exceptions import InvalidOriginalUrlError
from app.domain.value_objects.original_url import OriginalUrl


logger = logging.getLogger(__name__)

# Шаблон ключа для short_url (хранится значение original URL)
_KEY_TEMPLATE: Final = "short_url:{short_url_id}"

# Время жизни кеша. Используется volatile-lfu в Redis.
_TTL_SECONDS: Final = 24 * 60 * 60


@final
class RedisShortUrlCache:
    """
    Кеш short URL через Redis, реализует ShortUrlCacheProtocol.

    Ошибки Redis воспринимаются как отсутствие кеша, ошибки логируются.
    """

    def __init__(self, redis: Redis, ttl_seconds: int = _TTL_SECONDS) -> None:
        self._redis = redis
        self._ttl_seconds = ttl_seconds

    async def get_original_url(self, short_url_id: int) -> OriginalUrl | None:
        """Возвращает original URL из Redis или None (нет в кеше или Redis недоступен)."""
        key = _KEY_TEMPLATE.format(short_url_id=short_url_id)

        try:
            raw_original_url = await self._redis.get(key)
        except (RedisError, OSError):
            # exc_info=True - к логу прикрепляется стек вызовов исключения
            logger.warning("Redis недоступен при чтении %s", key, exc_info=True)
            return None

        if raw_original_url is None:
            return None

        try:
            return OriginalUrl(str(raw_original_url))
        except InvalidOriginalUrlError:
            logger.warning("В кеше невалидный original URL по ключу %s", key)
            return None

    async def set_original_url(self, short_url_id: int, original_url: OriginalUrl) -> None:
        """Кладет original URL в Redis с TTL. Ошибка Redis логируется, не пробрасывается выше."""
        key = _KEY_TEMPLATE.format(short_url_id=short_url_id)
        try:
            await self._redis.set(key, original_url.value, ex=self._ttl_seconds)
        except (RedisError, OSError):
            logger.warning("Redis недоступен при записи %s", key, exc_info=True)
