from collections.abc import Callable

import pytest

from app.application.interfaces.uow import UnitOfWorkProtocol
from app.application.services.max_id_tracker import MaxIdTracker
from app.domain.entities.short_url import ShortUrl
from app.domain.value_objects.original_url import OriginalUrl
from tests.fakes import FakeUnitOfWork


async def _add_short_urls(uow: FakeUnitOfWork, count: int) -> None:
    """Создает count число short URL через fake uow."""
    async with uow:
        for _ in range(count):
            await uow.short_urls.add(
                ShortUrl(original_url=OriginalUrl("https://example.com"), state_ip="127.0.0.1")
            )
        await uow.commit()


class TestMaxIdTracker:
    async def test_accepts_any_id_before_first_refresh(
        self, uow_factory: Callable[[], UnitOfWorkProtocol]
    ) -> None:
        """Пока значения нет, фильтр ничего не отсеивает."""
        tracker = MaxIdTracker(uow_factory=uow_factory)

        assert tracker.can_exist(100)

    async def test_refresh_on_empty_table_uses_zero(
        self, uow_factory: Callable[[], UnitOfWorkProtocol]
    ) -> None:
        """Для пустой таблицы max id считается нулем."""
        tracker = MaxIdTracker(uow_factory=uow_factory)

        await tracker.refresh()

        assert tracker.can_exist(MaxIdTracker.MAX_ID_BUFFER)
        assert not tracker.can_exist(MaxIdTracker.MAX_ID_BUFFER + 1)

    async def test_refresh_takes_max_id_from_db(
        self, uow: FakeUnitOfWork, uow_factory: Callable[[], UnitOfWorkProtocol]
    ) -> None:
        """После refresh максимальный допустимый id = max_id + max_id_buffer."""
        count = 3

        await _add_short_urls(uow, count=count)
        tracker = MaxIdTracker(uow_factory=uow_factory)

        await tracker.refresh()

        assert tracker.can_exist(count + MaxIdTracker.MAX_ID_BUFFER)
        assert not tracker.can_exist(count + MaxIdTracker.MAX_ID_BUFFER + 1)

    async def test_update_to_max_raises_limit(
        self, uow_factory: Callable[[], UnitOfWorkProtocol]
    ) -> None:
        """update_to_max поднимает max id, но не уменьшает."""
        new_max_id = 100

        tracker = MaxIdTracker(uow_factory=uow_factory)
        await tracker.refresh()

        tracker.update_to_max(new_max_id)
        assert tracker.can_exist(new_max_id + MaxIdTracker.MAX_ID_BUFFER)

        # max id обновляется меньшим значением
        tracker.update_to_max(max(new_max_id - 1, 1))
        assert tracker.can_exist(new_max_id + MaxIdTracker.MAX_ID_BUFFER)

    async def test_failed_refresh_keeps_old_value(
        self, uow: FakeUnitOfWork, uow_factory: Callable[[], UnitOfWorkProtocol]
    ) -> None:
        """Ошибка БД пробрасывается, прежнее значение max_id остается."""
        count = 3

        await _add_short_urls(uow, count=count)
        state = {"fail": False}

        def factory() -> UnitOfWorkProtocol:
            if state["fail"]:
                raise RuntimeError("БД недоступна")
            return uow_factory()

        tracker = MaxIdTracker(factory)
        await tracker.refresh()

        state["fail"] = True
        with pytest.raises(RuntimeError):
            await tracker.refresh()

        assert tracker.can_exist(count + MaxIdTracker.MAX_ID_BUFFER)
        assert not tracker.can_exist(count + MaxIdTracker.MAX_ID_BUFFER + 1)
