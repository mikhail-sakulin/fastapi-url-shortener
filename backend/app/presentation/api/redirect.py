"""
Редирект GET /{slug}. Находится вне ./v1/routes/short_urls.py, так как
маршрут вне версионирования API.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, status
from fastapi.responses import RedirectResponse

from app.application.use_cases.resolve_short_url import ResolveShortUrlUseCase
from app.presentation.api.deps import get_resolve_short_url_use_case
from app.presentation.api.openapi import NOT_FOUND_RESPONSE


router = APIRouter(tags=["Redirect"])


@router.get(
    "/{slug}",
    status_code=status.HTTP_302_FOUND,
    response_class=RedirectResponse,
    summary="Перейти по short URL",
    responses={
        status.HTTP_302_FOUND: {
            "description": "Редирект на исходный URL.",
            "headers": {
                "Location": {
                    "description": "Исходный URL, на который нужно перейти.",
                    "schema": {"type": "string", "format": "uri"},
                    "example": "https://example.com/articles/?page=2&sort=asc",
                }
            },
        },
        status.HTTP_404_NOT_FOUND: NOT_FOUND_RESPONSE,
    },
)
async def redirect_to_original_url(
    slug: Annotated[
        str, Path(title="Slug", description="Идентификатор short URL", examples=["aB3x9Z"])
    ],
    use_case: Annotated[ResolveShortUrlUseCase, Depends(get_resolve_short_url_use_case)],
) -> RedirectResponse:
    """
    Редиректит с short URL на original URL.

    Ответ всегда `302 Found` с заголовком `Location`: редирект временный, не кешируется браузером.
    """
    original_url = await use_case(slug)
    return RedirectResponse(url=original_url.value, status_code=status.HTTP_302_FOUND)
