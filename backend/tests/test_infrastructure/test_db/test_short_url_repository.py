from dataclasses import replace
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.entities.short_url import ShortUrl
from app.domain.value_objects.original_url import OriginalUrl
from app.infrastructure.db.repositories.short_url import ShortUrlRepository


def _make_short_url() -> ShortUrl:
    return ShortUrl(original_url=OriginalUrl("https://example.com/a?b=1"), state_ip="203.0.113.1")


class TestShortUrlRepository:
    async def test_saved_entity_is_read_back_from_db(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Short URL сохраняется в БД и читается из БД."""
        short_url = _make_short_url()

        async with session_factory() as session:
            new_id = await ShortUrlRepository(session).add(short_url)
            await session.commit()

        async with session_factory() as session:
            short_url_in_db = await ShortUrlRepository(session).get_by_id(new_id)

        assert short_url_in_db == replace(short_url, id=new_id)

    async def test_get_unknown_id_returns_none(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Для несуществующего id возвращается None."""
        async with session_factory() as session:
            assert await ShortUrlRepository(session).get_by_id(100) is None

    async def test_get_max_id_returns_largest_id(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Возвращается наибольший id среди записей."""
        async with session_factory() as session:
            repository = ShortUrlRepository(session)
            await repository.add(_make_short_url())
            last_id = await repository.add(_make_short_url())
            await session.commit()

        async with session_factory() as session:
            assert await ShortUrlRepository(session).get_max_id() == last_id

    async def test_get_max_id_returns_none_for_empty_table(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Для пустой таблицы возвращается None."""
        async with session_factory() as session:
            assert await ShortUrlRepository(session).get_max_id() is None

    async def test_add_clicks_increments_counter_and_sets_last_accessed(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Клики по ссылке прибавляются к clicks_count, last_accessed_at задается."""
        accessed_at = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)
        short_url = _make_short_url()
        new_clicks_count = 5

        async with session_factory() as session:
            new_id = await ShortUrlRepository(session).add(short_url)
            await session.commit()

        async with session_factory() as session:
            await ShortUrlRepository(session).add_clicks({new_id: new_clicks_count}, accessed_at)
            await session.commit()

        async with session_factory() as session:
            found_short_url = await ShortUrlRepository(session).get_by_id(new_id)

        assert found_short_url is not None
        assert found_short_url.clicks_count == new_clicks_count
        assert found_short_url.last_accessed_at == accessed_at

    async def test_add_clicks_accumulates_on_repeated_calls(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Повторные добавления кликов не перезаписывают имеющееся значение."""
        accessed_at = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)
        short_url = _make_short_url()
        new_clicks_count = 5

        async with session_factory() as session:
            new_id = await ShortUrlRepository(session).add(short_url)
            await session.commit()

        for _ in range(2):
            async with session_factory() as session:
                await ShortUrlRepository(session).add_clicks(
                    {new_id: new_clicks_count}, accessed_at
                )
                await session.commit()

        async with session_factory() as session:
            found_short_url = await ShortUrlRepository(session).get_by_id(new_id)

        assert found_short_url is not None
        assert found_short_url.clicks_count == new_clicks_count * 2

    async def test_add_clicks_updates_only_given_ids(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Несколько записей обновляются одним вызовом, другие записи не затрагиваются."""
        accessed_at = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)
        first_id_clicks_count = 2
        second_id_clicks_count = 10

        async with session_factory() as session:
            repository = ShortUrlRepository(session)
            first_id = await repository.add(_make_short_url())
            second_id = await repository.add(_make_short_url())
            untouched_id = await repository.add(_make_short_url())
            await session.commit()

        async with session_factory() as session:
            await ShortUrlRepository(session).add_clicks(
                {first_id: first_id_clicks_count, second_id: second_id_clicks_count}, accessed_at
            )
            await session.commit()

        async with session_factory() as session:
            repository = ShortUrlRepository(session)
            first = await repository.get_by_id(first_id)
            second = await repository.get_by_id(second_id)
            untouched = await repository.get_by_id(untouched_id)

        assert first is not None and first.clicks_count == first_id_clicks_count
        assert second is not None and second.clicks_count == second_id_clicks_count
        assert untouched is not None
        assert untouched.clicks_count == 0
        assert untouched.last_accessed_at is None

    async def test_add_clicks_ignores_unknown_id(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Неизвестный id не вызывает ошибку и ничего не создает."""
        unknown_short_url_id = 100

        async with session_factory() as session:
            repository = ShortUrlRepository(session)
            await repository.add_clicks(
                {unknown_short_url_id: 1}, accessed_at=datetime(2026, 10, 5, 12, 0, tzinfo=UTC)
            )

            assert await repository.get_by_id(unknown_short_url_id) is None
