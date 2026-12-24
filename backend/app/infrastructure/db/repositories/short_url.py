from collections.abc import Mapping
from datetime import datetime
from typing import final

from sqlalchemy import BigInteger, column, func, select, update, values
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

    async def add_clicks(self, deltas: Mapping[int, int], accessed_at: datetime) -> None:
        """Прибавляет число переходов по short URL к числу в БД и задает last_accessed_at."""
        if not deltas:
            return

        # values() создает виртуальную таблицу из переданных данных:
        # {10: 5, 25: 12} -> (VALUES (10, 5), (25, 12)) AS deltas (id, delta)
        # В SQLAlchemy и PostgreSQL можно взаимодействовать как с таблицей, хранится в ОП.
        deltas_table = values(
            column("id", BigInteger),
            column("delta", BigInteger),
            name="deltas",
        ).data(list(deltas.items()))

        stmt = (
            update(ShortUrlModel)
            .where(ShortUrlModel.id == deltas_table.c.id)
            .values(
                # Прибавление на стороне БД
                clicks_count=ShortUrlModel.clicks_count + deltas_table.c.delta,
                last_accessed_at=accessed_at,
            )
            # Отключает синхронизацию ORM-сессии с БД после выполнения массового запроса,
            # не будет лишнего SELECT после выполнения запроса для обновления данных в
            # ORM-объектах. Действует только на текущий запрос.
            .execution_options(synchronize_session=False)
        )

        await self._session.execute(stmt)
