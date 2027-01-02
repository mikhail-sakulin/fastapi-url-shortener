from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response, status

from app.application.exceptions import InvalidTokenError
from app.application.use_cases.login_user import LoginUserUseCase
from app.application.use_cases.logout_all_sessions import LogoutAllSessionsUseCase
from app.application.use_cases.logout_user import LogoutUserUseCase
from app.application.use_cases.refresh_tokens import RefreshTokensUseCase
from app.application.use_cases.register_user import RegisterUserUseCase
from app.presentation.api.cookies import (
    REFRESH_COOKIE_NAME,
    clear_refresh_cookie,
    set_refresh_cookie,
)
from app.presentation.api.deps import (
    get_client_ip,
    get_cookie_secure,
    get_current_user_id,
    get_login_user_use_case,
    get_logout_all_sessions_use_case,
    get_logout_user_use_case,
    get_refresh_tokens_use_case,
    get_refresh_ttl,
    get_register_user_use_case,
)
from app.presentation.api.openapi import (
    EMAIL_ALREADY_EXISTS_RESPONSE,
    INVALID_ACCESS_TOKEN_RESPONSE,
    INVALID_CREDENTIALS_RESPONSE,
    INVALID_REFRESH_TOKEN_RESPONSE,
    INVALID_USER_DATA_RESPONSE,
    LOGOUT_RESPONSE,
    TOKENS_RESPONSE,
)
from app.presentation.api.v1.schemas import (
    LoginUserRequest,
    RegisterUserRequest,
    TokenResponse,
    UserResponse,
)


router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Зарегистрироваться",
    response_description="Пользователь зарегистрирован.",
    responses={
        status.HTTP_400_BAD_REQUEST: INVALID_USER_DATA_RESPONSE,
        status.HTTP_409_CONFLICT: EMAIL_ALREADY_EXISTS_RESPONSE,
    },
)
async def register(
    body: RegisterUserRequest,
    client_ip: Annotated[str, Depends(get_client_ip)],
    use_case: Annotated[RegisterUserUseCase, Depends(get_register_user_use_case)],
) -> UserResponse:
    """Регистрирует пользователя. Логин выполняется отдельным запросом."""
    user = await use_case(body.username, body.email, body.password.get_secret_value(), client_ip)
    return UserResponse.from_entity(user)


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    summary="Войти",
    response_description="Вход выполнен.",
    responses={
        status.HTTP_200_OK: TOKENS_RESPONSE,
        status.HTTP_401_UNAUTHORIZED: INVALID_CREDENTIALS_RESPONSE,
    },
)
async def login(
    body: LoginUserRequest,
    response: Response,
    client_ip: Annotated[str, Depends(get_client_ip)],
    use_case: Annotated[LoginUserUseCase, Depends(get_login_user_use_case)],
    refresh_ttl: Annotated[timedelta, Depends(get_refresh_ttl)],
    cookie_secure: Annotated[bool, Depends(get_cookie_secure)],
) -> TokenResponse:
    """
    Выполняет вход по email и паролю.

    Access-токен возвращается в теле ответа, refresh-токен - в HttpOnly cookie.
    """
    tokens = await use_case(body.email, body.password.get_secret_value(), client_ip)

    set_refresh_cookie(response, tokens.refresh_token, refresh_ttl, secure=cookie_secure)

    # Ответ (весь HTTP-ответ) с токенами не должен сохраняться в кешах, если не задано явно
    # значение "no-store", другие промежуточные узлы в сети могут задать кеш ответа сами (как
    # Nginx добавить в заголовке Cache-Control для кеша в браузере у клиента, так и сами
    # промежуточные узлы закешировать у себя ответ без изменения заголовков).
    response.headers["Cache-Control"] = "no-store"

    return TokenResponse(access_token=tokens.access_token)


@router.post(
    "/refresh",
    status_code=status.HTTP_200_OK,
    summary="Обновить access и refresh токены",
    response_description="Токены обновлены.",
    responses={
        status.HTTP_200_OK: TOKENS_RESPONSE,
        status.HTTP_401_UNAUTHORIZED: INVALID_REFRESH_TOKEN_RESPONSE,
    },
)
async def refresh(
    response: Response,
    use_case: Annotated[RefreshTokensUseCase, Depends(get_refresh_tokens_use_case)],
    refresh_ttl: Annotated[timedelta, Depends(get_refresh_ttl)],
    cookie_secure: Annotated[bool, Depends(get_cookie_secure)],
    refresh_token: Annotated[str | None, Cookie(alias=REFRESH_COOKIE_NAME)] = None,
) -> TokenResponse:
    """
    Выдает новую пару токенов по refresh-токену из cookie.

    Прежний refresh-токен после этого недействителен, повторное его использование удаляет сессию.

    Кука refresh_token объявлена как str | None (как необязательная), чтобы при ее отсутствии в
    запросе возвращалось 401 (ручка сама проверяет и вызывает исключение, обработчик вернет 401),
    а не 422 от FastAPI.
    """
    if refresh_token is None:
        raise InvalidTokenError("Невалидный токен")

    tokens = await use_case(refresh_token)

    # Добавление refresh-куки в ответ
    set_refresh_cookie(response, tokens.refresh_token, refresh_ttl, secure=cookie_secure)
    response.headers["Cache-Control"] = "no-store"

    return TokenResponse(access_token=tokens.access_token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Выйти",
    response_description="Выход выполнен.",
    responses={status.HTTP_204_NO_CONTENT: LOGOUT_RESPONSE},
)
async def logout(
    response: Response,
    use_case: Annotated[LogoutUserUseCase, Depends(get_logout_user_use_case)],
    cookie_secure: Annotated[bool, Depends(get_cookie_secure)],
    refresh_token: Annotated[str | None, Cookie(alias=REFRESH_COOKIE_NAME)] = None,
) -> None:
    """
    Выход пользователя, удаляет текущую refresh-сессию и удаляет cookie с refresh-токеном.

    Ответ всегда 204, даже если cookie нет или токен недействителен.
    """
    if refresh_token is not None:
        await use_case(refresh_token)

    clear_refresh_cookie(response, secure=cookie_secure)


@router.post(
    "/logout-all",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Выйти со всех устройств",
    response_description="Все сессии на всех устройствах завершены.",
    responses={
        status.HTTP_204_NO_CONTENT: LOGOUT_RESPONSE,
        status.HTTP_401_UNAUTHORIZED: INVALID_ACCESS_TOKEN_RESPONSE,
    },
)
async def logout_all(
    response: Response,
    user_id: Annotated[int, Depends(get_current_user_id)],
    use_case: Annotated[LogoutAllSessionsUseCase, Depends(get_logout_all_sessions_use_case)],
    cookie_secure: Annotated[bool, Depends(get_cookie_secure)],
) -> None:
    """Удаляет все refresh-сессии пользователя и cookie с refresh-токеном."""
    await use_case(user_id)

    # Удаляет куку с refresh-токеном
    clear_refresh_cookie(response, secure=cookie_secure)
