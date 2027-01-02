import pytest
from fastapi import status
from httpx import AsyncClient, Response

from app.presentation.api.cookies import REFRESH_COOKIE_NAME


# Пути эндпоинтов
_REGISTER_URL = "/api/v1/auth/register"
_LOGIN_URL = "/api/v1/auth/login"
_REFRESH_URL = "/api/v1/auth/refresh"
_ME_URL = "/api/v1/users/me"
_PASSWORD_CHANGE_URL = "/api/v1/users/me/password"

# Корректное тело запроса регистрации
_BODY = {"username": "new_user", "email": "user@example.com", "password": "strong-pass"}

_NEW_PASSWORD = "new-strong-pass"


def _bearer_header(access_token: str) -> dict[str, str]:
    """Заголовок Authorization с токеном."""
    return {"Authorization": f"Bearer {access_token}"}


async def _login(client: AsyncClient, password: str = _BODY["password"]) -> Response:
    """Выполняет вход зарегистрированного пользователя."""
    return await client.post(_LOGIN_URL, json={"email": _BODY["email"], "password": password})


class TestGetMe:
    """GET /api/v1/users/me."""

    async def test_return_profile_of_current_user(self, client: AsyncClient) -> None:
        """По валидному access-токену возвращаются данные пользователя."""
        register_response = await client.post(_REGISTER_URL, json=_BODY)
        login_response = await _login(client)
        access_token = login_response.json()["access_token"]

        response = await client.get(_ME_URL, headers=_bearer_header(access_token))

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == register_response.json()

    @pytest.mark.parametrize(
        "headers",
        [{}, _bearer_header("invalid"), {"Authorization": "Basic dXNlcjpwYXNz"}],
        ids=["no_header", "invalid_token", "wrong_scheme"],
    )
    async def test_reject_request_without_valid_token(
        self, client: AsyncClient, headers: dict[str, str]
    ) -> None:
        """Если токена нет, он невалидный или неверная схема, возвращается 401."""
        response = await client.get(_ME_URL, headers=headers)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert response.headers["www-authenticate"] == "Bearer"

    async def test_reject_refresh_token(self, client: AsyncClient) -> None:
        """Refresh-токен нельзя использовать вместо access."""
        await client.post(_REGISTER_URL, json=_BODY)
        login_response = await _login(client)
        refresh_token = login_response.cookies[REFRESH_COOKIE_NAME]

        response = await client.get(_ME_URL, headers=_bearer_header(refresh_token))

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestChangePassword:
    """PUT /api/v1/users/me/password."""

    async def test_change_password_and_end_sessions(self, client: AsyncClient) -> None:
        """Старый пароль и прежний refresh-токен не работают, вход с новым паролем выполняется."""
        await client.post(_REGISTER_URL, json=_BODY)
        login_response = await _login(client)
        access_token = login_response.json()["access_token"]
        refresh_token = login_response.cookies[REFRESH_COOKIE_NAME]

        response = await client.put(
            _PASSWORD_CHANGE_URL,
            json={"current_password": _BODY["password"], "new_password": _NEW_PASSWORD},
            headers=_bearer_header(access_token),
        )

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert "Max-Age=0" in response.headers["set-cookie"]

        refresh_response = await client.post(
            _REFRESH_URL, headers={"Cookie": f"{REFRESH_COOKIE_NAME}={refresh_token}"}
        )
        assert refresh_response.status_code == status.HTTP_401_UNAUTHORIZED

        assert (await _login(client)).status_code == status.HTTP_401_UNAUTHORIZED

        assert (await _login(client, _NEW_PASSWORD)).status_code == status.HTTP_200_OK

    async def test_reject_wrong_current_password(self, client: AsyncClient) -> None:
        """При неверном текущем пароле возвращается 400, пароль не меняется."""
        await client.post(_REGISTER_URL, json=_BODY)
        login_response = await _login(client)
        access_token = login_response.json()["access_token"]

        response = await client.put(
            _PASSWORD_CHANGE_URL,
            json={"current_password": "wrong-pass", "new_password": _NEW_PASSWORD},
            headers=_bearer_header(access_token),
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "set-cookie" not in response.headers
        assert (await _login(client)).status_code == status.HTTP_200_OK

    async def test_reject_request_without_token(self, client: AsyncClient) -> None:
        """Без access-токена возвращается 401."""
        response = await client.put(
            _PASSWORD_CHANGE_URL,
            json={"current_password": _BODY["password"], "new_password": _NEW_PASSWORD},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
