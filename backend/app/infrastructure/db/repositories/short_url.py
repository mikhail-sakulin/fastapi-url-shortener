from typing import final

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.short_url import ShortUrl
from app.infrastructure.db.mappers.short_url import to_entity, to_model
from app.infrastructure.db.models.short_url import ShortUrlModel


@final
class ShortUrlRepository:
    """Репозиторий short URL на SQLAlchemy, реализует ShortUrlRepositoryProtocol."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, short_url: ShortUrl) -> int:
        """Добавляет ссылку в БД и возвращает присвоенный id. Транзакцию не коммитит."""
        model = to_model(short_url)
        self._session.add(model)
        await self._session.flush()
        return model.id

    async def get_by_id(self, short_url_id: int) -> ShortUrl | None:
        """Возвращает ссылку по id или None, если такой записи нет."""
        model: ShortUrlModel | None = await self._session.get(ShortUrlModel, short_url_id)
        return to_entity(model) if model is not None else None

    async def get_max_id(self) -> int | None:
        """Возвращает максимальный id или None, если записей нет."""
        stmt = select(func.max(ShortUrlModel.id))
        result = await self._session.execute(stmt)
        max_id: int | None = result.scalar_one()
        return max_id
