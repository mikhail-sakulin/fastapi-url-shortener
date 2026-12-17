import asyncio
import contextlib

from app.infrastructure.background import run_periodically


class TestRunPeriodically:
    async def test_action_is_called_repeatedly(self) -> None:
        """Action вызывается постоянно."""
        # Счетчик вызовов action
        calls = 0
        # Число вызовов action, которое нужно дождаться
        target_calls = 3
        # Флаг синхронизации корутин. Изначально флаг False, тест будет ждать, пока
        # флаг не станет равным True (его выставит action на третьем вызове). Используется,
        # чтобы тест дождался нужного числа вызовов action.
        three_calls = asyncio.Event()

        async def action() -> None:
            nonlocal calls
            calls += 1
            if calls >= target_calls:
                three_calls.set()

        task = asyncio.create_task(run_periodically(action, 0.01, name="test"))
        try:
            # asyncio.wait_for(awaitable, timeout) - ждёт завершения awaitable объекта и
            # ограничивает ожидание таймаутом, если timeout сработал, то awaitable отменяется и
            # wait_for бросает исключение TimeoutError.
            #
            # Используется вместо await three_calls.wait() для выставления таймаута, чтобы тест не
            # завис, если флаг не будет выставлен.
            await asyncio.wait_for(three_calls.wait(), timeout=2)
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

        assert calls >= target_calls

    async def test_exception_does_not_stop_loop(self) -> None:
        """Исключение в action не останавливает цикл вызовов action."""
        calls = 0
        target_calls = 2
        two_calls = asyncio.Event()

        async def action() -> None:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RuntimeError("БД недоступна")
            two_calls.set()

        task = asyncio.create_task(run_periodically(action, 0.01, name="test"))
        try:
            await asyncio.wait_for(two_calls.wait(), timeout=2)
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

        assert calls >= target_calls
