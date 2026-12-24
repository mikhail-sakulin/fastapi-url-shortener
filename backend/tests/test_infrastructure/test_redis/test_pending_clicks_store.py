import pytest
from redis.asyncio import Redis

from app.infrastructure.redis.click_counter import PENDING_CLICKS_KEY, RedisClickCounter
from app.infrastructure.redis.pending_clicks import FLUSHING_CLICKS_KEY, RedisPendingClicksStore


@pytest.fixture
def store(clean_redis_client: Redis) -> RedisPendingClicksStore:
    """
    Хранилище с переходами по short URL через реальный Redis, данные очищаются до и после теста.
    """
    return RedisPendingClicksStore(clean_redis_client)


@pytest.fixture
def click_counter(clean_redis_client: Redis) -> RedisClickCounter:
    """Счетчик кликов, которым в тестах создаются накопленные клики."""
    return RedisClickCounter(clean_redis_client)


class TestTakePendingClicks:
    async def test_returns_empty_when_no_clicks(
        self, store: RedisPendingClicksStore, clean_redis_client: Redis
    ) -> None:
        """При отсутствии кликов возвращается пустой словарь."""
        assert await store.take_pending_clicks() == {}
        assert await clean_redis_client.exists(FLUSHING_CLICKS_KEY) == 0

    async def test_return_accumulated_clicks(
        self,
        store: RedisPendingClicksStore,
        click_counter: RedisClickCounter,
        clean_redis_client: Redis,
    ) -> None:
        """Статистика кликов возвращается как словарь, в Redis меняется имя ключа."""
        short_url_id_1 = 5
        short_url_id_2 = 10

        await click_counter.increment(short_url_id_1)
        await click_counter.increment(short_url_id_1)
        await click_counter.increment(short_url_id_2)

        assert await store.take_pending_clicks() == {short_url_id_1: 2, short_url_id_2: 1}

        # exists возвращает число существующих ключей из переданных
        assert await clean_redis_client.exists(PENDING_CLICKS_KEY) == 0
        assert await clean_redis_client.exists(FLUSHING_CLICKS_KEY) == 1

    async def test_clicks_during_flush_go_to_new_hash_table(
        self,
        store: RedisPendingClicksStore,
        click_counter: RedisClickCounter,
        clean_redis_client: Redis,
    ) -> None:
        """Клик после take_pending_clicks попадает в новый pending."""
        short_url_id = 5

        await click_counter.increment(short_url_id)
        await store.take_pending_clicks()

        await click_counter.increment(short_url_id)

        # hget (Hash Get) - получить значение из хеш-таблицы
        assert await clean_redis_client.hget(PENDING_CLICKS_KEY, str(short_url_id)) == "1"

    async def test_returns_same_hash_table_until_cleared(
        self,
        store: RedisPendingClicksStore,
        click_counter: RedisClickCounter,
        clean_redis_client: Redis,
    ) -> None:
        """
        Пока хеш-таблица, прочитанная через take_pending_clicks, не удалена, возвращается она же.
        """
        short_url_id = 5

        await click_counter.increment(short_url_id)
        first_hash_table = await store.take_pending_clicks()

        # Новый клик, пока предыдущие данные не записаны в БД
        await click_counter.increment(short_url_id)
        second_hash_table = await store.take_pending_clicks()

        assert first_hash_table == {short_url_id: 1}
        assert second_hash_table == first_hash_table

        # Новый клик существует
        assert await clean_redis_client.hget(PENDING_CLICKS_KEY, str(short_url_id)) == "1"


class TestClearTakenClicks:
    async def test_clear_taken_clicks_allows_next_hash_table(
        self,
        store: RedisPendingClicksStore,
        click_counter: RedisClickCounter,
        clean_redis_client: Redis,
    ) -> None:
        """После clear_taken_clicks следующий take_pending_clicks возвращает новые клики."""
        short_url_id_1 = 5
        short_url_id_2 = 10

        await click_counter.increment(short_url_id_1)
        await store.take_pending_clicks()
        await store.clear_taken_clicks()

        assert await clean_redis_client.exists(FLUSHING_CLICKS_KEY) == 0

        await click_counter.increment(short_url_id_2)

        assert await store.take_pending_clicks() == {short_url_id_2: 1}

    async def test_discard_without_hash_table_does_nothing(
        self, store: RedisPendingClicksStore
    ) -> None:
        """Если хеш-таблицы с кликами нет, clear_taken_clicks не вызывает исключения."""
        await store.clear_taken_clicks()
