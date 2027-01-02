"""Модуль для работы с cookie, в которой передается refresh-токен."""

from datetime import timedelta
from typing import Final

from fastapi import Response


REFRESH_COOKIE_NAME: Final[str] = "refresh_token"
# Браузер отправляет cookie только на заданные эндпоинты (аутентификации)
REFRESH_COOKIE_PATH: Final[str] = "/api/v1/auth"


def set_refresh_cookie(
    response: Response, refresh_token: str, max_age: timedelta, *, secure: bool
) -> None:
    """
    Добавляет в ответ cookie с refresh-токеном.

    HttpOnly - cookie недоступна из JavaScript (защита от кражи токена при XSS).
    SameSite=Strict - cookie не отправляется с запросами с других сайтов (защита от CSRF).
    """
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=int(max_age.total_seconds()),
        path=REFRESH_COOKIE_PATH,
        secure=secure,
        httponly=True,
        samesite="strict",
    )


def clear_refresh_cookie(response: Response, *, secure: bool) -> None:
    """Добавляет в ответ удаление cookie с refresh-токеном (Max-Age=0)."""
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        secure=secure,
        httponly=True,
        samesite="strict",
    )
