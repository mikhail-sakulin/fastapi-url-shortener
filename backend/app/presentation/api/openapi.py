"""Описание API для OpenAPI."""

from typing import Any

from fastapi.routing import APIRoute

from app.domain.value_objects.username import Username
from app.presentation.api.openapi_schemas import ErrorResponse


API_VERSION = "1.0.0"

API_SUMMARY = "API сервиса сокращения ссылок."

API_DESCRIPTION = """"""

API_TAGS: list[dict[str, Any]] = [
    {
        "name": "Short URLs",
        "description": "Создание коротких ссылок.",
    },
    {
        "name": "Redirect",
        "description": (
            "Публичный переход по короткой ссылке. Находится вне версионирования API. "
            "Адрес вида `/<slug>`."
        ),
    },
    {
        "name": "Auth",
        "description": "Регистрация и аутентификация пользователей.",
    },
    {
        "name": "Users",
        "description": "Текущий пользователь.",
    },
]


# APIRoute - класс одного эндпоинта, экземпляры создаются
# неявно при @router.get(...) / @app.post(...).
# APIRouter - класс группы маршрутов.
def generate_operation_id(route: APIRoute) -> str:
    """
    operationID - технический ID эндпоинта, по умолчанию <имя функции>_<URL>_<HTTP-метод>. Задается
    как только имя функции.
    """
    return route.name


# Шаблоны ответов (схемы и примеры) для OpenAPI.
INVALID_ORIGINAL_URL_RESPONSE: dict[str, Any] = {
    "model": ErrorResponse,
    "description": "Переданный URL не прошел проверку.",
    "content": {
        "application/json": {
            "examples": {
                "scheme": {
                    "summary": "Недопустимая схема",
                    "value": {"detail": "допускаются только схемы: http, https"},
                },
                "empty": {
                    "summary": "Пустой URL",
                    "value": {"detail": "URL не может быть пустым"},
                },
                "whitespace": {
                    "summary": "Пробелы в URL",
                    "value": {"detail": "URL не должен содержать пробельных символов"},
                },
            }
        }
    },
}

NOT_FOUND_RESPONSE: dict[str, Any] = {
    "model": ErrorResponse,
    "description": "Short URL не найден (в том числе если slug имеет неверный формат).",
    "content": {"application/json": {"example": {"detail": "Short URL не найден"}}},
}

INTERNAL_ERROR_RESPONSE: dict[str, Any] = {
    "model": ErrorResponse,
    "description": "Внутренняя ошибка сервера.",
    "content": {"application/json": {"example": {"detail": "Внутренняя ошибка сервера"}}},
}

INVALID_USER_DATA_RESPONSE: dict[str, Any] = {
    "model": ErrorResponse,
    "description": "Данные пользователя не прошли проверку.",
    "content": {
        "application/json": {
            "examples": {
                "username": {
                    "summary": "Неверный username",
                    "value": {
                        "detail": f"username: от {Username.MIN_LENGTH} до {Username.MAX_LENGTH} "
                        f"символов, только буквы, цифры и _"
                    },
                },
                "email": {
                    "summary": "Неверный email",
                    "value": {"detail": "Неверный формат email"},
                },
                "common_password": {
                    "summary": "Распространенный пароль",
                    "value": {"detail": "Пароль слишком распространен"},
                },
            }
        }
    },
}

EMAIL_ALREADY_EXISTS_RESPONSE: dict[str, Any] = {
    "model": ErrorResponse,
    "description": "Email уже занят другим пользователем.",
    "content": {"application/json": {"example": {"detail": "Email уже занят"}}},
}

INVALID_CREDENTIALS_RESPONSE: dict[str, Any] = {
    "model": ErrorResponse,
    "description": "Неверный email или пароль.",
    "content": {"application/json": {"example": {"detail": "Неверный email или пароль"}}},
}

# Описание успешного ответа, в котором устанавливается refresh cookie
TOKENS_RESPONSE: dict[str, Any] = {
    "headers": {
        "Set-Cookie": {
            "description": "Cookie `refresh_token` с refresh-токеном.",
            "schema": {
                "type": "string",
                "example": (
                    # HttpOnly - cookie недоступна из JavaScript.
                    # SameSite=Strict - cookie не отправляется с запросами с других сайтов.
                    # Secure - отправка только по HTTPS, отключается через COOKIE_SECURE=false
                    "refresh_token=<jwt>; HttpOnly; Max-Age=1209600; "
                    "Path=/api/v1/auth; SameSite=strict; Secure"
                ),
            },
        }
    },
}

INVALID_REFRESH_TOKEN_RESPONSE: dict[str, Any] = {
    "model": ErrorResponse,
    "description": "Refresh-токена нет, он недействителен или уже использован.",
    "content": {"application/json": {"example": {"detail": "Невалидный токен"}}},
}

LOGOUT_RESPONSE: dict[str, Any] = {
    "headers": {
        "Set-Cookie": {
            "description": "Удаление cookie `refresh_token`.",
            "schema": {
                "type": "string",
                "example": (
                    'refresh_token=""; Max-Age=0; Path=/api/v1/auth; HttpOnly; '
                    "SameSite=strict; Secure"
                ),
            },
        }
    },
}

INVALID_ACCESS_TOKEN_RESPONSE: dict[str, Any] = {
    "model": ErrorResponse,
    "description": "Access-токена нет или он недействителен.",
    "content": {"application/json": {"example": {"detail": "Невалидный токен"}}},
}

INVALID_PASSWORD_CHANGE_RESPONSE: dict[str, Any] = {
    "model": ErrorResponse,
    "description": "Неверный текущий пароль или новый пароль не прошел проверку.",
    "content": {
        "application/json": {
            "examples": {
                "current_password": {
                    "summary": "Неверный текущий пароль",
                    "value": {"detail": "Неверный текущий пароль"},
                },
                "same_password": {
                    "summary": "Пароль не изменился",
                    "value": {"detail": "Новый пароль совпадает с текущим"},
                },
                "common_password": {
                    "summary": "Распространенный пароль",
                    "value": {"detail": "Пароль слишком распространен"},
                },
            }
        }
    },
}
