import pytest
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.entities.short_url import ShortUrl
from app.domain.services.slug_codec import SlugCodec
from app.domain.value_objects.original_url import OriginalUrl
from app.domain.value_objects.slug import Slug
from app.infrastructure.db.uow import SqlAlchemyUnitOfWork


async def _create_short_url(
    session_factory: async_sessionmaker[AsyncSession],
    slug_codec: SlugCodec,
    raw_original_url: str,
) -> Slug:
    """
    Сохраняет short URL в БД и возвращает ее slug.

    Для тестов редиректа не используется POST эндопоинт, чтобы не зависеть от него.
    """
    short_url = ShortUrl(original_url=OriginalUrl(raw_original_url), state_ip="127.0.0.1")

    async with SqlAlchemyUnitOfWork(session_factory) as uow:
        new_id = await uow.short_urls.add(short_url)
        await uow.commit()

    return slug_codec.encode(new_id)


class TestRedirect:
    """GET /{slug}."""

    async def test_redirect_to_original_url(
        self,
        client: AsyncClient,
        session_factory: async_sessionmaker[AsyncSession],
        slug_codec: SlugCodec,
    ) -> None:
        """Редирект для существующего slug: 302 ответ и original URL в заголовке Location."""
        raw_original_url = "https://example.com/articles/?page=2&sort=asc"
        slug = await _create_short_url(session_factory, slug_codec, raw_original_url)

        response = await client.get(f"/{slug.value}")

        assert response.status_code == status.HTTP_302_FOUND
        assert response.headers["location"] == raw_original_url

    async def test_unknown_slug_returns_404(
        self, client: AsyncClient, slug_codec: SlugCodec
    ) -> None:
        """При корректном Slug, но отсутствии записи в БД, возвращается 404."""
        slug = slug_codec.encode(100)

        response = await client.get(f"/{slug.value}")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "detail" in response.json()

    @pytest.mark.parametrize(
        "raw_slug",
        [
            "abc",  # короче 6 символов
            "abcdefg",  # длиннее 6 символов
            "abc-ef",  # недопустимый символ
            "zzzzzz",  # формат верный, но сервис такой slug выдать не мог (больше MAX_ID)
        ],
    )
    async def test_invalid_slug_returns_404(self, client: AsyncClient, raw_slug: str) -> None:
        """При невалидном slug также возвращается 404."""
        response = await client.get(f"/{raw_slug}")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "detail" in response.json()

    async def test_create_short_url_and_redirect_by_slug(self, client: AsyncClient) -> None:
        """Сквозной тест: создание через POST, переход по полученному slug."""
        raw_original_url = "https://example.com"

        create_response = await client.post(
            "/api/v1/short-urls", json={"original_url": raw_original_url}
        )
        slug = create_response.json()["slug"]

        response = await client.get(f"/{slug}")

        assert response.status_code == status.HTTP_302_FOUND
        assert response.headers["location"] == raw_original_url
