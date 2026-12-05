"""
Маршруты для работы с short URL, кроме GET /{slug}.

Редирект GET /{slug} находится в app/presentation/api/redirect.py, так как
этот маршрут вне версионирования API.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.application.use_cases.create_short_url import CreateShortUrlUseCase
from app.presentation.api.deps import get_client_ip, get_create_short_url_use_case
from app.presentation.api.openapi import INVALID_ORIGINAL_URL_RESPONSE
from app.presentation.api.v1.schemas import CreateShortUrlRequest, CreateShortUrlResponse


router = APIRouter(prefix="/short-urls", tags=["Short URLs"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Создать short URL",
    response_description="Short URL создана.",
    responses={
        status.HTTP_400_BAD_REQUEST: INVALID_ORIGINAL_URL_RESPONSE,
    },
)
async def create_short_url(
    body: CreateShortUrlRequest,
    client_ip: Annotated[str, Depends(get_client_ip)],
    use_case: Annotated[CreateShortUrlUseCase, Depends(get_create_short_url_use_case)],
) -> CreateShortUrlResponse:
    """
    Создает short URL для переданного URL и возвращает slug.

    Каждый вызов создает новую ссылку: для одного и того же URL slug будет разным.
    """
    slug = await use_case(body.original_url, client_ip)
    return CreateShortUrlResponse(slug=slug.value)
