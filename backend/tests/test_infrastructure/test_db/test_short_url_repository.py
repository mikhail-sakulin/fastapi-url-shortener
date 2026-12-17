from dataclasses import replace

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
