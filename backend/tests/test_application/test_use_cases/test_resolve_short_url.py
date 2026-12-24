import pytest

from app.application.exceptions import ShortUrlNotFoundError
from app.application.services.max_id_tracker import MaxIdTracker
from app.application.use_cases.create_short_url import CreateShortUrlUseCase
from app.application.use_cases.resolve_short_url import ResolveShortUrlUseCase
from app.domain.exceptions import InvalidSlugError
from app.domain.services.slug_codec import SlugCodec
from app.domain.value_objects.original_url import OriginalUrl
from tests.fakes import FakeClickCounter, FakeShortUrlCache, FakeUnitOfWork


class TestResolveShortUrl:
    async def test_return_original_url_of_created_link(
        self,
        create_short_url_use_case: CreateShortUrlUseCase,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
    ) -> None:
        """Созданная short URL возвращает нужный original url."""
        raw_original_url = "https://example.com"
        client_ip = "203.0.113.1"

        slug_vo = await create_short_url_use_case(
            raw_original_url=raw_original_url, client_ip=client_ip
        )
        original_url_value = await resolve_short_url_use_case(slug_vo.value)

        assert original_url_value == OriginalUrl(value=raw_original_url)

    async def test_unknown_slug_raises_not_found(
        self,
        slug_codec: SlugCodec,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
    ) -> None:
        """
        Вызывается ShortUrlNotFoundError, если формат slug корректный,
        но записи с таким id не найдено.
        """
        slug = slug_codec.encode(100)

        with pytest.raises(ShortUrlNotFoundError):
            await resolve_short_url_use_case(slug.value)

    @pytest.mark.parametrize(
        "raw_slug",
        [
            "abc",
            "abc-ef",
            "zzzzzz",
        ],
    )
    async def test_invalid_slug_never_reaches_db(
        self,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
        uow: FakeUnitOfWork,
        cache: FakeShortUrlCache,
        raw_slug: str,
    ) -> None:
        """Невалидный slug отклоняется до обращения к БД."""
        with pytest.raises(InvalidSlugError):
            await resolve_short_url_use_case(raw_slug)

        assert uow.entered_count == 0
        assert cache.storage == {}


class TestResolveShortUrlCache:
    """Проверка работы use case с кешем."""

    async def test_cache_miss_reads_db_and_fills_cache(
        self,
        create_short_url_use_case: CreateShortUrlUseCase,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
        cache: FakeShortUrlCache,
        slug_codec: SlugCodec,
    ) -> None:
        """При отсутствии кеша short URL берется из БД и кладется в кеш."""
        raw_original_url = "https://example.com"
        slug_vo = await create_short_url_use_case(
            raw_original_url=raw_original_url, client_ip="203.0.113.1"
        )
        short_url_id = slug_codec.decode(slug_vo)

        assert short_url_id not in cache.storage

        await resolve_short_url_use_case(slug_vo.value)

        assert cache.storage[short_url_id] == OriginalUrl(raw_original_url)

    async def test_cache_hit_does_not_touch_db(
        self,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
        uow: FakeUnitOfWork,
        cache: FakeShortUrlCache,
        slug_codec: SlugCodec,
    ) -> None:
        """При наличии кеша для short URL БД не используется."""
        short_url_id = 100
        cached_url = OriginalUrl("https://example.com")
        cache.storage[short_url_id] = cached_url

        slug_vo = slug_codec.encode(short_url_id)
        result = await resolve_short_url_use_case(slug_vo.value)

        assert result == cached_url
        assert uow.entered_count == 0

    async def test_not_found_is_not_cached(
        self,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
        cache: FakeShortUrlCache,
        slug_codec: SlugCodec,
    ) -> None:
        """Несуществующая short URL не попадает в кеш."""
        slug_vo = slug_codec.encode(100)

        with pytest.raises(ShortUrlNotFoundError):
            await resolve_short_url_use_case(slug_vo.value)

        assert cache.storage == {}


class TestResolveShortUrlMaxIdFilter:
    """Проверка работы use case с MaxIdTracker."""

    async def test_id_above_limit_is_rejected_without_db_and_cache(
        self,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
        max_id_tracker: MaxIdTracker,
        uow: FakeUnitOfWork,
        cache: FakeShortUrlCache,
        slug_codec: SlugCodec,
    ) -> None:
        """id short URL больше max_id + max_id_buffer отклоняется до обращения к кешу и к БД."""
        # Для пустой таблицы max_id = 0, допустимы id до MAX_ID_BUFFER
        await max_id_tracker.refresh()
        entered_before = uow.entered_count

        # id больше допустимого вызывает исключение
        slug_vo = slug_codec.encode(MaxIdTracker.MAX_ID_BUFFER + 1)
        with pytest.raises(ShortUrlNotFoundError):
            await resolve_short_url_use_case(slug_vo.value)

        # refresh заходил в uow, сравнивается со значением до вызова
        # не было обращений в БД
        assert uow.entered_count == entered_before
        # не было обращений в кеш
        assert cache.storage == {}

    async def test_id_within_limit_goes_to_db(
        self,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
        max_id_tracker: MaxIdTracker,
        uow: FakeUnitOfWork,
        slug_codec: SlugCodec,
    ) -> None:
        """
        Для id short URL больше max_id, но не больше max_id + max_id_buffer выполняется запрос в БД,
        но записи не находится.
        """
        await max_id_tracker.refresh()
        entered_before = uow.entered_count

        # Максимальный id с учетом buffer проходит проверку, но не находится в БД
        slug_vo = slug_codec.encode(MaxIdTracker.MAX_ID_BUFFER)
        with pytest.raises(ShortUrlNotFoundError):
            await resolve_short_url_use_case(slug_vo.value)

        assert uow.entered_count == entered_before + 1


class TestResolveShortUrlClicks:
    """Проверка работы use case со счетчиком кликов."""

    async def test_click_counted_when_read_from_db(
        self,
        create_short_url_use_case: CreateShortUrlUseCase,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
        click_counter: FakeClickCounter,
        slug_codec: SlugCodec,
    ) -> None:
        """Переход по ссылке засчитывается, если она прочитана из БД."""
        slug_vo = await create_short_url_use_case("https://example.com", "203.0.113.1")

        await resolve_short_url_use_case(slug_vo.value)

        assert click_counter.clicks == {slug_codec.decode(slug_vo): 1}

    async def test_click_counted_when_read_from_cache(
        self,
        resolve_short_url_use_case: ResolveShortUrlUseCase,
        cache: FakeShortUrlCache,
        click_counter: FakeClickCounter,
        slug_codec: SlugCodec,
    ) -> None:
        """Переход по ссылке засчитывается, если она прочитана из кеша."""
        short_url_id = 5
        # OriginalUrl заносится в кеш
        cache.storage[short_url_id] = OriginalUrl("https://example.com")

        # Читается из кеша дважды
        await resolve_short_url_use_case(slug_codec.encode(short_url_id).value)
        await resolve_short_url_use_case(slug_codec.encode(short_url_id).value)

        assert click_counter.clicks == {short_url_id: 2}
