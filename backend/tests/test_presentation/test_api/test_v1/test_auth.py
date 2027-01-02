import pytest
from fastapi import status
from httpx import AsyncClient

from app.domain.value_objects.username import Username
from app.presentation.api.cookies import REFRESH_COOKIE_NAME
from tests.fakes import BLOCKED_PASSWORDS


# Путь эндпоинтов
_REGISTER_URL = "/api/v1/auth/register"
_LOGIN_URL = "/api/v1/auth/login"
_REFRESH_URL = "/api/v1/auth/refresh"
_LOGOUT_URL = "/api/v1/auth/logout"
_LOGOUT_ALL_URL = "/api/v1/auth/logout-all"
# Корректное тело запроса
_BODY = {"username": "new_user", "email": "user@example.com", "password": "strong-pass"}


async def _register_login_and_get_refresh_token(client: AsyncClient) -> str:
    """Регистрирует пользователя, выполняет вход и возвращает refresh-токен из cookie."""
    await client.post(_REGISTER_URL, json=_BODY)
    response = await client.post(
        _LOGIN_URL, json={"email": _BODY["email"], "password": _BODY["password"]}
    )
    return response.cookies[REFRESH_COOKIE_NAME]


def _cookie_header(refresh_token: str) -> dict[str, str]:
    """
    Заголовок Cookie с refresh-токеном.

    Клиент (httpx) сам не отправит cookie с флагом Secure по http, поэтому заголовок задается явно.
    """
    return {"Cookie": f"{REFRESH_COOKIE_NAME}={refresh_token}"}


class TestRegister:
    """POST /api/v1/auth/register."""

    async def test_successful_registration_return_201(self, client: AsyncClient) -> None:
        """Успешная регистрация."""
        response = await client.post(_REGISTER_URL, json=_BODY)

        assert response.status_code == status.HTTP_201_CREATED

        body = response.json()

        assert set(body) == {"id", "username", "email", "created_at"}
        assert body["username"] == _BODY["username"]
        assert body["email"] == _BODY["email"]

    async def test_taken_email_returns_409(self, client: AsyncClient) -> None:
        """При повторной регистрации с тем же email возвращается ответ с 409 статусом."""
        await client.post(_REGISTER_URL, json=_BODY)

        response = await client.post(_REGISTER_URL, json=_BODY)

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
        response = await client.post(_REGISTER_URL, json={**_BODY, field: value})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "detail" in response.json()


class TestLogin:
    """POST /api/v1/auth/login."""

    async def test_return_access_token_and_refresh_cookie(self, client: AsyncClient) -> None:
        """Access-токен приходит в теле ответа, refresh-токен - в cookie с нужными атрибутами."""
        # Создание пользователя
        await client.post(_REGISTER_URL, json=_BODY)

        # Логин
        response = await client.post(
            _LOGIN_URL, json={"email": _BODY["email"], "password": _BODY["password"]}
        )

        assert response.status_code == status.HTTP_200_OK
        assert set(response.json()) == {"access_token", "token_type"}
        assert response.headers["cache-control"] == "no-store"

        cookie = response.headers["set-cookie"].lower()
        assert cookie.startswith("refresh_token=")
        for attribute in (
            "httponly",
            "secure",
            "samesite=strict",
            "path=/api/v1/auth",
            "max-age=1209600",
        ):
            assert attribute in cookie

    @pytest.mark.parametrize(
        ("email", "password"),
        [
            ("unknown@example.com", _BODY["password"]),
            (_BODY["email"], "wrong-pass1"),
        ],
    )
    async def test_reject_wrong_credentials(
        self, client: AsyncClient, email: str, password: str
    ) -> None:
        """При неверном email или пароле возвращается 401 без cookie."""
        await client.post(_REGISTER_URL, json=_BODY)

        response = await client.post(_LOGIN_URL, json={"email": email, "password": password})

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert response.headers["www-authenticate"] == "Bearer"
        assert "set-cookie" not in response.headers


class TestRefresh:
    """POST /api/v1/auth/refresh."""

    async def test_return_new_tokens(self, client: AsyncClient) -> None:
        """Возвращаются новый access-токен и новый refresh-токен в cookie."""
        # AsyncClient из httpx сохраняет состояние сессии между запросами, имеет хранилище кук
        old_refresh_token = await _register_login_and_get_refresh_token(client)

        # Кука добавляется в запрос принудительно в обход хранилища кук клиента httpx.
        # Отправка headers не заменяет имеющиеся у клиента, а дополняет.
        response = await client.post(_REFRESH_URL, headers=_cookie_header(old_refresh_token))

        assert response.status_code == status.HTTP_200_OK
        assert set(response.json()) == {"access_token", "token_type"}
        assert response.headers["cache-control"] == "no-store"
        assert response.cookies[REFRESH_COOKIE_NAME] != old_refresh_token

    async def test_end_session_on_token_reuse(self, client: AsyncClient) -> None:
        """Повторное использование старого токена дает 401, новый токен тоже перестает работать."""
        old_refresh_token = await _register_login_and_get_refresh_token(client)
        response = await client.post(_REFRESH_URL, headers=_cookie_header(old_refresh_token))
        new_refresh_token = response.cookies[REFRESH_COOKIE_NAME]

        used_token_response = await client.post(
            _REFRESH_URL, headers=_cookie_header(old_refresh_token)
        )
        new_token_after_used_token_response = await client.post(
            _REFRESH_URL, headers=_cookie_header(new_refresh_token)
        )

        assert used_token_response.status_code == status.HTTP_401_UNAUTHORIZED
        assert new_token_after_used_token_response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.parametrize("headers", [{}, _cookie_header("invalid")])
    async def test_reject_missing_or_invalid_token(
        self, client: AsyncClient, headers: dict[str, str]
    ) -> None:
        """Без cookie или с поврежденным токеном возвращается 401."""
        response = await client.post(_REFRESH_URL, headers=headers)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert response.headers["www-authenticate"] == "Bearer"
        assert "set-cookie" not in response.headers


class TestLogout:
    """POST /api/v1/auth/logout."""

    async def test_end_session(self, client: AsyncClient) -> None:
        """После выхода refresh-токен больше нерабочий."""
        refresh_token = await _register_login_and_get_refresh_token(client)

        logout_response = await client.post(_LOGOUT_URL, headers=_cookie_header(refresh_token))
        refreshed_response = await client.post(_REFRESH_URL, headers=_cookie_header(refresh_token))

        assert logout_response.status_code == status.HTTP_204_NO_CONTENT
        assert "Max-Age=0" in logout_response.headers["set-cookie"]
        assert refreshed_response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.parametrize("headers", [{}, _cookie_header("invalid")])
    async def test_clear_cookie_without_valid_token(
        self, client: AsyncClient, headers: dict[str, str]
    ) -> None:
        """Без cookie или с поврежденным токеном возвращается 204, cookie удаляется."""
        response = await client.post(_LOGOUT_URL, headers=headers)

        assert response.status_code == status.HTTP_204_NO_CONTENT
        cookie = response.headers["set-cookie"]
        # При "Max-Age=0" браузер удаляет куку
        assert "Max-Age=0" in cookie
        assert "Path=/api/v1/auth" in cookie


class TestLogoutAll:
    """POST /api/v1/auth/logout-all."""

    async def test_end_all_sessions(self, client: AsyncClient) -> None:
        """После выхода все refresh-токен пользователя не работают, удаляются все refresh-сессии."""
        await client.post(_REGISTER_URL, json=_BODY)

        credentials = {"email": _BODY["email"], "password": _BODY["password"]}
        first_login = await client.post(_LOGIN_URL, json=credentials)
        second_login = await client.post(_LOGIN_URL, json=credentials)

        access_token = first_login.json()["access_token"]
        logout_all_response = await client.post(
            _LOGOUT_ALL_URL, headers={"Authorization": f"Bearer {access_token}"}
        )

        assert logout_all_response.status_code == status.HTTP_204_NO_CONTENT
        assert "Max-Age=0" in logout_all_response.headers["set-cookie"]

        for login_response in (first_login, second_login):
            refresh_token = login_response.cookies[REFRESH_COOKIE_NAME]
            refresh_response = await client.post(
                _REFRESH_URL, headers=_cookie_header(refresh_token)
            )
            assert refresh_response.status_code == status.HTTP_401_UNAUTHORIZED
