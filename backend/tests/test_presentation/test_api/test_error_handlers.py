from fastapi import FastAPI, status
from httpx import AsyncClient

from app.application.interfaces.uow import UnitOfWorkProtocol
from app.domain.services.slug_codec import SlugCodec
from app.presentation.api.deps import get_uow
from tests.fakes import FakeUnitOfWork


class TestInternalServerError:
    """При необработанных исключениях возвращается 500 ответ."""

    async def test_unexpected_error_returns_500(
        self, application: FastAPI, client_no_raise: AsyncClient
    ) -> None:
        """При любом необработанном исключении возвращается 500 ответ."""

        def failing_get_uow() -> UnitOfWorkProtocol:
            raise RuntimeError

        application.dependency_overrides[get_uow] = failing_get_uow

        response = await client_no_raise.post(
            "/api/v1/short-urls", json={"original_url": "http://example.com"}
        )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "detail" in response.json()

    async def test_id_out_of_range_returns_500(
        self, application: FastAPI, client_no_raise: AsyncClient
    ) -> None:
        """
        При возникновении IdOutOfRangeError (id вышел за диапазон кодирования slug)
        возвращается 500, так как это ошибка сервиса, а не клиента.
        """

        def fake_get_uow() -> UnitOfWorkProtocol:
            # FakeUnitOfWork в CreateShortUrlUseCase вернет ID больше SlugCodec.MAX_ID, затем
            # slug_codec.encode(new_id) вызове исключение IdOutOfRangeError.
            return FakeUnitOfWork(first_id=SlugCodec.MAX_ID + 1)

        application.dependency_overrides[get_uow] = fake_get_uow

        response = await client_no_raise.post(
            "/api/v1/short-urls", json={"original_url": "http://example.com"}
        )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "detail" in response.json()
