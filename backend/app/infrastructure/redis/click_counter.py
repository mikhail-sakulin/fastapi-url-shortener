import logging
from typing import Final, final

from redis.asyncio import Redis
from redis.exceptions import RedisError


logger = logging.getLogger(__name__)


# Хеш-таблица в Redis с накопленными кликами: ключ - ID short URL, значение - число кликов.
PENDING_CLICKS_KEY: Final = "clicks:pending"


@final
class RedisClickCounter:
    """
    Счетчик переходов по ссылке (кликов) в Redis, реализует ClickCounterProtocol.

    Клики подсчитываются в Redis, воркер периодически добавляет их в БД. Ошибка логируется,
    выше она не пробрасывается, клик в статистике теряется.
    """

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def increment(self, short_url_id: int) -> None:
        """Увеличивает счетчик ссылки на 1 (HINCRBY). Ошибка Redis логируется."""
        try:
            # HINCRBY (Hash Increment By) атомарна (во время выполнения другой процесс не мешает):
            # параллельные клики не затирают друг друга. Если ключа в хеше нет, он создается со
            # значением 0 перед увеличением. Хеш-таблица в случае отсутствия также создается пустая.
            # HINCRBY возвращает новое значение, но в коде это не используется.
            await self._redis.hincrby(PENDING_CLICKS_KEY, str(short_url_id), 1)
        except (RedisError, OSError):
            logger.warning(
                "Redis недоступен при подсчете клика по id %s", short_url_id, exc_info=True
            )
