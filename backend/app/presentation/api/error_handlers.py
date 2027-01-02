from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.application.exceptions import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidCurrentPasswordError,
    InvalidTokenError,
    ShortUrlNotFoundError,
    UserNotFoundError,
)
from app.domain.exceptions import (
    InvalidEmailError,
    InvalidOriginalUrlError,
    InvalidPasswordError,
    InvalidSlugError,
    InvalidUsernameError,
)


def register_error_handlers(app: FastAPI) -> None:
    """Регистрирует обработчики исключений."""

    @app.exception_handler(InvalidOriginalUrlError)
    async def invalid_original_url_handler(
        request: Request, exc: InvalidOriginalUrlError
    ) -> JSONResponse:
        """Невалидный original URL."""
        return JSONResponse(
            content={"detail": str(exc)},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # Для скрытия логики реализации slug клиенту возвращается один ответ.
    @app.exception_handler(InvalidSlugError)
    @app.exception_handler(ShortUrlNotFoundError)
    async def short_url_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
        """Slug неверного формата или ссылки с таким slug не существует."""
        return JSONResponse(
            content={"detail": "Short URL не найден"},
            status_code=status.HTTP_404_NOT_FOUND,
        )

    # Необработанные исключения (в том числе IdOutOfRangeError) отдаются в общем формате.
    # При указании Exception после отправки ответа клиенту заново вызывается исключение (в
    # ServerErrorMiddleware Starlette) и traceback пишется в консоль.
    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        """Необработанные исключения."""
        return JSONResponse(
            content={"detail": "Внутренняя ошибка сервера"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @app.exception_handler(InvalidUsernameError)
    @app.exception_handler(InvalidEmailError)
    @app.exception_handler(InvalidPasswordError)
    async def invalid_user_data_handler(request: Request, exc: Exception) -> JSONResponse:
        """Невалидные данные пользователя."""
        return JSONResponse(
            content={"detail": str(exc)},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @app.exception_handler(EmailAlreadyExistsError)
    async def email_already_exists_handler(
        request: Request, exc: EmailAlreadyExistsError
    ) -> JSONResponse:
        """Email занят, на него уже зарегистрирован пользователь."""
        return JSONResponse(
            content={"detail": str(exc)},
            status_code=status.HTTP_409_CONFLICT,
        )

    @app.exception_handler(InvalidCredentialsError)
    async def invalid_credentials_handler(
        request: Request, exc: InvalidCredentialsError
    ) -> JSONResponse:
        """Неверный email или пароль."""
        return JSONResponse(
            content={"detail": str(exc)},
            status_code=status.HTTP_401_UNAUTHORIZED,
            # При ответе с 401 кодом по стандарту HTTP нужно в заголовке показать
            # клиенту схему аутентификации.
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(InvalidTokenError)
    async def invalid_token_handler(request: Request, exc: InvalidTokenError) -> JSONResponse:
        """Токен отсутствует или недействителен."""
        return JSONResponse(
            content={"detail": str(exc)},
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(UserNotFoundError)
    async def user_not_found_handler(request: Request, exc: UserNotFoundError) -> JSONResponse:
        """Пользователя, выполняющего запрос, нет или он удален."""
        return JSONResponse(
            content={"detail": str(exc)},
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(InvalidCurrentPasswordError)
    async def invalid_current_password_handler(
        request: Request, exc: InvalidCurrentPasswordError
    ) -> JSONResponse:
        """Неверный текущий пароль при смене пароля."""
        return JSONResponse(
            content={"detail": str(exc)},
            status_code=status.HTTP_400_BAD_REQUEST,
        )
