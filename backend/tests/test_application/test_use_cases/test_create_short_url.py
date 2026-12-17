import pytest

from app.application.services.max_id_tracker import MaxIdTracker
from app.application.use_cases.create_short_url import CreateShortUrlUseCase
from app.domain.exceptions import IdOutOfRangeError, InvalidOriginalUrlError
from app.domain.services.slug_codec import SlugCodec
from app.domain.value_objects.original_url import OriginalUrl
from tests.fakes import FakeUnitOfWork


class TestCreateShortUrl:
    async def test_save_link_and_return_its_slug(
        self, uow: FakeUnitOfWork, slug_codec: SlugCodec, max_id_tracker: MaxIdTracker
    ) -> None:
        """Ссылка сохранена, slug декодируется в id созданной записи."""
        use_case = CreateShortUrlUseCase(
            uow=uow, slug_codec=slug_codec, max_id_tracker=max_id_tracker
        )

        raw_original_url = "https://example.com"
        client_ip = "203.0.113.1"
        slug = await use_case(raw_original_url=raw_original_url, client_ip=client_ip)

        saved_short_url = uow.short_urls.committed[slug_codec.decode(slug)]

        assert len(uow.short_urls.committed) == 1
        assert saved_short_url.original_url == OriginalUrl(raw_original_url)
        assert saved_short_url.state_ip == client_ip

    async def test_same_url_gives_different_slugs(
        self, uow: FakeUnitOfWork, slug_codec: SlugCodec, max_id_tracker: MaxIdTracker
    ) -> None:
        """Каждый вызов создает новую запись."""
        use_case = CreateShortUrlUseCase(
            uow=uow, slug_codec=slug_codec, max_id_tracker=max_id_tracker
        )

        raw_original_url = "https://example.com"
        client_ip = "203.0.113.1"
        first_slug = await use_case(raw_original_url=raw_original_url, client_ip=client_ip)
        second_slug = await use_case(raw_original_url=raw_original_url, client_ip=client_ip)

        assert first_slug != second_slug
        assert len(uow.short_urls.committed) == 2

    async def test_invalid_url_saves_nothing(
        self, uow: FakeUnitOfWork, slug_codec: SlugCodec, max_id_tracker: MaxIdTracker
    ) -> None:
        """Невалидный URL отклоняется до обращения к БД."""
        use_case = CreateShortUrlUseCase(
            uow=uow, slug_codec=slug_codec, max_id_tracker=max_id_tracker
        )

        with pytest.raises(InvalidOriginalUrlError):
            await use_case("ftp://example.com", "203.0.113.1")

        assert len(uow.short_urls.committed) == 0

    async def test_id_out_of_range_rolls_back(
        self, slug_codec: SlugCodec, max_id_tracker: MaxIdTracker
    ) -> None:
        """Если id вышел за диапазон кодирования, запись не сохраняется."""
        too_big_id = SlugCodec.MAX_ID + 1
        uow = FakeUnitOfWork(first_id=too_big_id)
        use_case = CreateShortUrlUseCase(
            uow=uow, slug_codec=slug_codec, max_id_tracker=max_id_tracker
        )

        with pytest.raises(IdOutOfRangeError):
            await use_case("https://example.com", "203.0.113.1")

        assert len(uow.short_urls.committed) == 0
        assert await uow.short_urls.get_by_id(too_big_id) is None

    async def test_creation_raises_max_id_limit(
        self,
        create_short_url_use_case: CreateShortUrlUseCase,
        max_id_tracker: MaxIdTracker,
    ) -> None:
        """После создания short URL max id увеличивается."""
        # Пустая таблица, max_id = 0
        await max_id_tracker.refresh()
        assert not max_id_tracker.can_exist(MaxIdTracker.MAX_ID_BUFFER + 1)

        # Создается запись с id = 1
        await create_short_url_use_case("https://example.com", "203.0.113.1")

        assert max_id_tracker.can_exist(MaxIdTracker.MAX_ID_BUFFER + 1)
