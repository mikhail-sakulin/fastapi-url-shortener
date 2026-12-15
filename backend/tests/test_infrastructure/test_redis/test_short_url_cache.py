from collections.abc import AsyncIterator

import pytest
from redis.asyncio import Redis

from app.config import get_settings
from app.domain.value_objects.original_url import OriginalUrl
from app.infrastructure.redis.cache import _KEY_TEMPLATE, _TTL_SECONDS, RedisShortUrlCache  # noqa
from app.infrastructure.redis.client import create_redis_client


@pytest.fixture
def cache(clean_redis_client: Redis) -> RedisShortUrlCache:
    """Кеш через реальный Redis, данные очищаются до и после теста."""
    return RedisShortUrlCache(clean_redis_client)


class TestRedisShortUrlCache:
    async def test_saved_url_is_read_back(self, cache: RedisShortUrlCache) -> None:
        """Записанный original URL читается обратно."""
        original_url_vo = OriginalUrl("https://example.com/a?b=1")

        await cache.set_original_url(5, original_url_vo)

        assert await cache.get_original_url(5) == original_url_vo

    async def test_missing_key_returns_none(self, cache: RedisShortUrlCache) -> None:
        """Если ключа нет, возвращается None."""
        assert await cache.get_original_url(5) is None

    async def test_value_is_stored_under_expected_key_with_ttl(
        self, cache: RedisShortUrlCache, clean_redis_client: Redis
    ) -> None:
        """Original URL лежит в кеше по заданному ключу с заданным TTL."""
        short_url_id = 5
        raw_original_url = "https://example.com"
        await cache.set_original_url(
            short_url_id=short_url_id, original_url=OriginalUrl(raw_original_url)
        )

        key = _KEY_TEMPLATE.format(short_url_id=short_url_id)

        assert await clean_redis_client.get(key) == raw_original_url
        ttl = await clean_redis_client.ttl(key)

        assert 0 < ttl <= _TTL_SECONDS

    async def test_invalid_value_in_cache_is_a_miss(
        self, cache: RedisShortUrlCache, clean_redis_client: Redis
    ) -> None:
        """Невалидный URL в кеше не вызывает исключение, воспринимается как отсутствие кеша."""
        short_url_id = 5
        key = _KEY_TEMPLATE.format(short_url_id=short_url_id)

        await clean_redis_client.set(key, "not a url")

        assert await cache.get_original_url(short_url_id) is None


class TestRedisUnavailable:
    """При недоступном Redis считается, что кеша нет, исключение не вызывается."""

    @pytest.fixture
    async def broken_cache(self) -> AsyncIterator[RedisShortUrlCache]:
        """Задается некорректный port, чтобы Redis стал недоступен."""
        settings = get_settings().redis.model_copy(update={"port": 6400})
        client = create_redis_client(settings, socket_connect_timeout=0.01, socket_timeout=0.01)
        try:
            yield RedisShortUrlCache(client)
        finally:
            await client.aclose()

    async def test_get_returns_none(self, broken_cache: RedisShortUrlCache) -> None:
        """Для GET при недоступном Redis возвращается None."""
        assert await broken_cache.get_original_url(5) is None

    async def test_set_does_not_raise(self, broken_cache: RedisShortUrlCache) -> None:
        """При SET при недоступном Redis не вызывается исключение."""
        await broken_cache.set_original_url(5, OriginalUrl("https://example.com"))
