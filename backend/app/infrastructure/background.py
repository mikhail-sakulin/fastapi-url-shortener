import asyncio
import logging
from collections.abc import Awaitable, Callable


logger = logging.getLogger(__name__)


async def run_periodically(
    action: Callable[[], Awaitable[None]],
    interval_seconds: float,
    name: str,
) -> None:
    """
    Бесконечно вызывает action, между вызовами ждет interval_seconds.

    Исключения action логируются, цикл продолжается.
    """
    while True:
        try:
            await action()
        except Exception:
            logger.warning("Ошибка в фоновой задаче %s", name, exc_info=True)
        await asyncio.sleep(interval_seconds)
