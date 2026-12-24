from collections.abc import AsyncIterator

import pytest
from redis.asyncio import Redis

from app.config import get_settings
from app.infrastructure.redis.click_counter import PENDING_CLICKS_KEY, RedisClickCounter
from app.infrastructure.redis.client import create_redis_client


@pytest.fixture
def click_counter(clean_redis_client: Redis) -> RedisClickCounter:
    """Счетчик через реальный Redis, данные очищаются до и после теста."""
    return RedisClickCounter(clean_redis_client)


class TestRedisClickCounter:
    async def test_increment_creates_counter(
        self, click_counter: RedisClickCounter, clean_redis_client: Redis
    ) -> None:
        """Первый переход по short URL создает ключ со значением 1 в кеше."""
        short_url_id = 10
        await click_counter.increment(short_url_id=short_url_id)

        # hget (Hash Get) - получить значение из хеш-таблицы
        assert await clean_redis_client.hget(PENDING_CLICKS_KEY, str(short_url_id)) == "1"

    async def test_increment_counts_per_short_url(
        self, click_counter: RedisClickCounter, clean_redis_client: Redis
    ) -> None:
        """Клики суммируются отдельно для каждой short URL."""
        short_url_id_1 = 5
        short_url_id_2 = 10

        for _ in range(2):
            await click_counter.increment(short_url_id_1)

        for _ in range(1):
            await click_counter.increment(short_url_id_2)

        assert await clean_redis_client.hgetall(PENDING_CLICKS_KEY) == {
            str(short_url_id_1): "2",
            str(short_url_id_2): "1",
        }

    async def test_pending_clicks_hash_has_no_ttl(
        self, click_counter: RedisClickCounter, clean_redis_client: Redis
    ) -> None:
        """У хеша нет TTL."""
        await click_counter.increment(5)

        # -2 - ключ не существует
        # -1 - ключ существует, но TTL нет
        # >= 0 - ключ существует, ему осталось существовать возвращенное значение секунд
        assert await clean_redis_client.ttl(PENDING_CLICKS_KEY) == -1


class TestRedisClickCounterUnavailable:
    """При недоступном Redis клик не подсчитывается, исключение не вызывается."""

    @pytest.fixture
    async def broken_counter(self) -> AsyncIterator[RedisClickCounter]:
        """Задается некорректный port, чтобы Redis стал недоступен."""
        settings = get_settings().redis.model_copy(update={"port": 6400})
        client = create_redis_client(settings, socket_connect_timeout=0.01, socket_timeout=0.01)
        try:
            yield RedisClickCounter(client)
        finally:
            await client.aclose()

    async def test_increment_does_not_raise(self, broken_counter: RedisClickCounter) -> None:
        """При недоступном Redis исключение не вызывается при подсчете клика."""
        await broken_counter.increment(5)
