import pytest
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.services.slug_codec import SlugCodec
from app.domain.value_objects.slug import Slug
from app.infrastructure.db.uow import SqlAlchemyUnitOfWork


# Путь эндпоинтов
_URL = "/api/v1/short-urls"


class TestCreateShortUrl:
    """POST /api/v1/short-urls."""

    async def test_return_201_and_save_short_url(
        self,
        client: AsyncClient,
        session_factory: async_sessionmaker[AsyncSession],
        slug_codec: SlugCodec,
    ) -> None:
        """Успешное создание short URL."""
        raw_original_url = "https://example.com"

        response = await client.post(_URL, json={"original_url": raw_original_url})

        assert response.status_code == status.HTTP_201_CREATED

        body = response.json()
        assert set(body) == {"slug"}
        # Валидация формата slug через создание value object
        slug_vo = Slug(body["slug"])

        # Проверка сохранения в БД
        async with SqlAlchemyUnitOfWork(session_factory) as uow:
            saved_short_url = await uow.short_urls.get_by_id(slug_codec.decode(slug_vo))

        assert saved_short_url is not None
        assert saved_short_url.original_url.value == raw_original_url

    @pytest.mark.parametrize(
        "raw_original_url",
        [
            "ftp://example.com",
            "",
            "https://exa mple.com",
        ],
    )
    async def test_invalid_url_returns_400(
        self, client: AsyncClient, raw_original_url: str
    ) -> None:
        """При невалидном original URL возвращается ответ с 400 статусом."""
        response = await client.post(_URL, json={"original_url": raw_original_url})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "detail" in response.json()
