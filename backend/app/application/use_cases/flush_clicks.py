from dataclasses import dataclass
from datetime import UTC, datetime
from typing import final

from app.application.interfaces.pending_clicks import PendingClicksStoreProtocol
from app.application.interfaces.uow import UnitOfWorkProtocol


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class FlushClicksUseCase:
    """
    Use case: перенос накопленных кликов из Redis в БД.

    Клики удаляются из хранилища после коммита в БД. При ппадении процесса между коммитом и
    удалением возможна повторная запись - гарантия доставки at-least-once (хотя бы один раз).

    Поля экземпляров:
        uow: UnitOfWorkProtocol - Unit of Work для работы с БД
        pending_clicks: PendingClicksStoreProtocol - хранилище накопленных кликов
    """

    uow: UnitOfWorkProtocol
    pending_clicks: PendingClicksStoreProtocol

    async def __call__(self) -> None:
        """
        Записывает накопленные клики в БД и очищает их в хранилище.

        Ошибки хранилища и БД не обрабатываются. Клики остаются в хранилище и будут
        записаны при следующем вызове.
        """
        clicks = await self.pending_clicks.take_pending_clicks()

        if not clicks:
            return

        # Дата и время последнего клика для short URL задаются с точностью до интервала
        # запуска воркера, использующего данный use case.
        accessed_at = datetime.now(UTC)

        async with self.uow:
            await self.uow.short_urls.add_clicks(clicks, accessed_at)
            await self.uow.commit()

        await self.pending_clicks.clear_taken_clicks()
