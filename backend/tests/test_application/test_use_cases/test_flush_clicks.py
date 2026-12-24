from datetime import UTC, datetime

import pytest
from pytest_mock import MockerFixture

from app.application.use_cases.flush_clicks import FlushClicksUseCase
from app.domain.entities.short_url import ShortUrl
from app.domain.value_objects.original_url import OriginalUrl
from tests.fakes import FakePendingClicksStore, FakeUnitOfWork


async def _add_short_url(uow: FakeUnitOfWork) -> int:
    """Создает закоммиченный short URL через fake uow и возвращает его id."""
    async with uow:
        new_id = await uow.short_urls.add(
            ShortUrl(original_url=OriginalUrl("https://example.com"), state_ip="127.0.0.1")
        )
        await uow.commit()
    return new_id


class TestFlushClicks:
    async def test_clicks_are_written_and_cleared(
        self,
        flush_clicks_use_case: FlushClicksUseCase,
        uow: FakeUnitOfWork,
        pending_clicks: FakePendingClicksStore,
    ) -> None:
        """Клики прибавляются к clicks_count, задается last_accessed_at, клики очищаются."""
        first_id = await _add_short_url(uow)
        second_id = await _add_short_url(uow)
        pending_clicks.pending = {first_id: 3, second_id: 1}

        before = datetime.now(UTC)
        await flush_clicks_use_case()
        after = datetime.now(UTC)

        first_short_url = uow.short_urls.committed[first_id]
        second_short_url = uow.short_urls.committed[second_id]

        assert first_short_url.clicks_count == 3
        assert second_short_url.clicks_count == 1
        assert first_short_url.last_accessed_at is not None
        assert before <= first_short_url.last_accessed_at <= after
        assert pending_clicks.taken is None
        assert pending_clicks.pending == {}

    async def test_no_clicks_does_not_touch_db(
        self, flush_clicks_use_case: FlushClicksUseCase, uow: FakeUnitOfWork
    ) -> None:
        """Без накопленных кликов обращения к БД нет."""
        await flush_clicks_use_case()

        assert uow.entered_count == 0


class TestFlushClicksDbFailure:
    """Падение БД не должно приводить к потере кликов."""

    async def test_failed_write_keeps_clicks(
        self,
        flush_clicks_use_case: FlushClicksUseCase,
        uow: FakeUnitOfWork,
        pending_clicks: FakePendingClicksStore,
        mocker: MockerFixture,
    ) -> None:
        """Если запись в БД упала, исключение пробрасывается, клики остаются в хранилище."""
        short_url_id = await _add_short_url(uow)
        pending_clicks.pending = {short_url_id: 4}

        add_clicks_mock = mocker.patch.object(
            uow.short_urls, "add_clicks", side_effect=RuntimeError("БД недоступна")
        )

        with pytest.raises(RuntimeError):
            await flush_clicks_use_case()

        add_clicks_mock.assert_awaited_once()
        assert pending_clicks.taken == {short_url_id: 4}
        assert uow.short_urls.committed[short_url_id].clicks_count == 0

    async def test_retry_after_failure_writes_clicks(
        self,
        flush_clicks_use_case: FlushClicksUseCase,
        uow: FakeUnitOfWork,
        pending_clicks: FakePendingClicksStore,
        mocker: MockerFixture,
    ) -> None:
        """После падения БД следующий вызов use case записывает клики в БД."""
        short_url_id = await _add_short_url(uow)
        pending_clicks.pending = {short_url_id: 4}

        original_add_clicks = uow.short_urls.add_clicks
        add_clicks_mock = mocker.patch.object(
            uow.short_urls, "add_clicks", side_effect=RuntimeError("БД недоступна")
        )

        with pytest.raises(RuntimeError):
            await flush_clicks_use_case()

        # БД снова доступна, мок вызывает настоящий метод
        add_clicks_mock.side_effect = original_add_clicks
        # Новый 1 клик в pending, 4 должны быть в taken
        pending_clicks.pending = {short_url_id: 1}

        await flush_clicks_use_case()
        # В БД записаны 4 клика из taken
        assert uow.short_urls.committed[short_url_id].clicks_count == 4

        # Следующий вызов use case добавляет в БД 1 новый клик из pending
        await flush_clicks_use_case()
        assert uow.short_urls.committed[short_url_id].clicks_count == 5  # 4 + 1
        assert pending_clicks.taken is None
        assert add_clicks_mock.await_count == 3
