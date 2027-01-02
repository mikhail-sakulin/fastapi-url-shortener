from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.application.use_cases.change_password import ChangePasswordUseCase
from app.domain.entities.user import User
from app.presentation.api.cookies import clear_refresh_cookie
from app.presentation.api.deps import (
    get_change_password_use_case,
    get_cookie_secure,
    get_current_user,
    get_current_user_id,
)
from app.presentation.api.openapi import (
    INVALID_ACCESS_TOKEN_RESPONSE,
    INVALID_PASSWORD_CHANGE_RESPONSE,
    LOGOUT_RESPONSE,
)
from app.presentation.api.v1.schemas import ChangePasswordRequest, UserResponse


router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    summary="Получить свой профиль",
    response_description="Профиль текущего пользователя.",
    responses={status.HTTP_401_UNAUTHORIZED: INVALID_ACCESS_TOKEN_RESPONSE},
)
async def get_me(user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    """Возвращает данные пользователя, которому выдан access-токен."""
    return UserResponse.from_entity(user)


@router.put(
    "/me/password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Сменить пароль",
    response_description="Пароль изменен, все refresh-сессии удалены.",
    responses={
        status.HTTP_204_NO_CONTENT: LOGOUT_RESPONSE,
        status.HTTP_400_BAD_REQUEST: INVALID_PASSWORD_CHANGE_RESPONSE,
        status.HTTP_401_UNAUTHORIZED: INVALID_ACCESS_TOKEN_RESPONSE,
    },
)
async def change_password(
    body: ChangePasswordRequest,
    response: Response,
    user_id: Annotated[int, Depends(get_current_user_id)],
    use_case: Annotated[ChangePasswordUseCase, Depends(get_change_password_use_case)],
    cookie_secure: Annotated[bool, Depends(get_cookie_secure)],
) -> None:
    """
    Меняет пароль пользователя, удаляет все refresh-сессии и cookie с refresh-токеном.

    После смены пароля нужно залогиниться заново.
    """
    await use_case(
        user_id,
        body.current_password.get_secret_value(),
        body.new_password.get_secret_value(),
    )

    clear_refresh_cookie(response, secure=cookie_secure)
