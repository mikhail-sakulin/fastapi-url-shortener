from typing import final

from pydantic import BaseModel, Field


@final
class ErrorResponse(BaseModel):
    """
    Схема ответа с кастомной ошибкой приложения.

    Ошибки формы запроса (422) формирует FastAPI с другим форматом.
    """

    detail: str = Field(
        title="Описание ошибки",
        description="Текст ошибки.",
    )
