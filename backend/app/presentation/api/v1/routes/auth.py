from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.application.use_cases.register_user import RegisterUserUseCase
from app.presentation.api.deps import get_client_ip, get_register_user_use_case
from app.presentation.api.openapi import EMAIL_ALREADY_EXISTS_RESPONSE, INVALID_USER_DATA_RESPONSE
from app.presentation.api.v1.schemas import RegisterUserRequest, RegisterUserResponse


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
) -> RegisterUserResponse:
    """Регистрирует пользователя. Логин выполняется отдельным запросом."""
    user = await use_case(body.username, body.email, body.password.get_secret_value(), client_ip)
    return RegisterUserResponse(id=user.id, username=user.username.value, email=user.email.value)
