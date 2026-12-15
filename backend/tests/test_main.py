from collections.abc import AsyncIterator

import pytest
from fastapi import status
from httpx import ASGITransport, AsyncClient
from sqlalchemy import URL

from app.config import get_settings
from app.main import create_app


@pytest.fixture
async def lifespan_client(
    test_database: URL, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[AsyncClient]:
    """
    HTTP-клиент приложения с lifespan.

    Lifespan берет настройки из get_settings(), через подмену значения переменной окружения
    POSTGRES_DB задается имя тестовой БД вместо dev.
    """
    assert test_database.database is not None
    # Подмена переменной окружения на время теста, после теста подмена автоматически уберется
    monkeypatch.setenv("POSTGRES_DB", test_database.database)

    # Сброс кеша (lru_cache) до и после теста
    get_settings.cache_clear()

    application = create_app()
    try:
        async with application.router.lifespan_context(application):
            transport = ASGITransport(app=application)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                yield client
    finally:
        get_settings.cache_clear()


async def test_lifespan(lifespan_client: AsyncClient) -> None:
    """Тестирование lifespan. В тестовой БД нет записей, поэтому ожидается ответ с 404 кодом."""
    response = await lifespan_client.get("/abc123")

    assert response.status_code == status.HTTP_404_NOT_FOUND
