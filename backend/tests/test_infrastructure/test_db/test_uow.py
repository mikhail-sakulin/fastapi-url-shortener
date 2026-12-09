from dataclasses import replace

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.entities.short_url import ShortUrl
from app.domain.value_objects.original_url import OriginalUrl
from app.infrastructure.db.uow import SqlAlchemyUnitOfWork


def _make_short_url() -> ShortUrl:
    return ShortUrl(original_url=OriginalUrl("https://example.com/a?b=1"), state_ip="203.0.113.1")


class TestUnitOfWork:
    async def test_committed_short_url_is_visible(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Созданный short URL коммитится, его можно прочитать."""
        short_url = _make_short_url()

        async with SqlAlchemyUnitOfWork(session_factory) as uow:
            new_id = await uow.short_urls.add(short_url)
            await uow.commit()

        short_url_with_id = replace(short_url, id=new_id)

        async with SqlAlchemyUnitOfWork(session_factory) as uow:
            assert await uow.short_urls.get_by_id(new_id) == short_url_with_id

    async def test_exit_without_commit_rollback(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Без коммита данные не добавляются в БД."""
        short_url = _make_short_url()

        async with SqlAlchemyUnitOfWork(session_factory) as uow:
            new_id = await uow.short_urls.add(short_url)

        async with SqlAlchemyUnitOfWork(session_factory) as uow:
            assert await uow.short_urls.get_by_id(new_id) is None

    async def test_exception_inside_block_rollback(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """При вызове исключения в блоке with до коммита данные не добавляются в БД."""
        short_url = _make_short_url()

        with pytest.raises(RuntimeError):
            async with SqlAlchemyUnitOfWork(session_factory) as uow:
                new_id = await uow.short_urls.add(short_url)
                raise RuntimeError()

        async with SqlAlchemyUnitOfWork(session_factory) as uow:
            assert await uow.short_urls.get_by_id(new_id) is None

    async def test_commit_outside_block_raises_exception(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        """Вызов коммита вне блока with вызывает исключение."""
        with pytest.raises(RuntimeError):
            await SqlAlchemyUnitOfWork(session_factory).commit()
