import pytest
from fastapi import status
from httpx import AsyncClient

from app.domain.value_objects.username import Username
from tests.fakes import BLOCKED_PASSWORDS


# Путь эндпоинта
_URL = "/api/v1/auth/register"
# Корректное тело запроса
_BODY = {"username": "new_user", "email": "user@example.com", "password": "strong-pass"}


class TestRegister:
    """POST /api/v1/auth/register."""

    async def test_successful_registration_return_201(self, client: AsyncClient) -> None:
        """Успешная регистрация."""
        response = await client.post(_URL, json=_BODY)

        assert response.status_code == status.HTTP_201_CREATED

        body = response.json()

        assert set(body) == {"id", "username", "email"}
        assert body["username"] == _BODY["username"]
        assert body["email"] == _BODY["email"]

    async def test_taken_email_returns_409(self, client: AsyncClient) -> None:
        """При повторной регистрации с тем же email возвращается ответ с 409 статусом."""
        await client.post(_URL, json=_BODY)

        response = await client.post(_URL, json=_BODY)

        assert response.status_code == status.HTTP_409_CONFLICT
        assert "detail" in response.json()

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("username", "a" * (Username.MIN_LENGTH - 1)),
            ("email", "not-email"),
            ("password", "short"),
            ("password", BLOCKED_PASSWORDS[0]),
        ],
    )
    async def test_invalid_data_returns_400(
        self, client: AsyncClient, field: str, value: str
    ) -> None:
        """При невалидном значении любого поля возвращается ответ с 400 статусом."""
        response = await client.post(_URL, json={**_BODY, field: value})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "detail" in response.json()
