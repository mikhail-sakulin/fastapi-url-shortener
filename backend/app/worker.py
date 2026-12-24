import asyncio
import contextlib
import logging
import signal
from typing import Final

from app.application.use_cases.flush_clicks import FlushClicksUseCase
from app.config import get_settings
from app.infrastructure.background import run_periodically
from app.infrastructure.db.session import create_app_async_engine, create_session_factory
from app.infrastructure.db.uow import SqlAlchemyUnitOfWork
from app.infrastructure.redis.client import create_redis_client
from app.infrastructure.redis.pending_clicks import RedisPendingClicksStore


logger = logging.getLogger(__name__)

# Период, с которым клики из Redis записываются в БД.
FLUSH_CLICKS_INTERVAL_SECONDS: Final[int] = 30


async def main() -> None:
    """Создает ресурсы, периодически записывает клики в БД и освобождает ресурсы при остановке."""
    settings = get_settings()

    engine = create_app_async_engine(settings.database.url)
    redis_client = create_redis_client(settings.redis)
    session_factory = create_session_factory(engine)

    flush_clicks = FlushClicksUseCase(
        uow=SqlAlchemyUnitOfWork(session_factory),
        pending_clicks=RedisPendingClicksStore(redis_client),
    )

    # Флаг для удержания процесса в рабочем состоянии до получения команды на остановку,
    # изначально False. Не дает main() завершиться сразу после запуска фоновой задачи и
    # не дает коду сразу завершиться при получении системного сигнала (ctrl + C или
    # остановка Docker) - снимает main() с паузы и передает управление в finally для
    # завершения воркера, финальной записи кликов и закрытия соединений.
    stop_event = asyncio.Event()

    # Получение текущего event loop, внутри которого выполняется main().
    loop = asyncio.get_running_loop()

    # Системные сигналы остановки процесса от ОС связываются с функцией stop_event.set - переводом
    # флага stop_event в True. Без этого при SIGINT (Ctrl+C) программа бы упала с
    # KeyboardInterrupt, а при SIGTERM (остановка Docker) ОС убила бы процесс, блок finally
    # бы не выполнялся.
    #
    # Не используется signal.signal(sig, stop_event.set), так как он не умеет работать с asyncio и
    # может вызвать stop_event.set посреди работы event loop, что может привести к его некорректной
    # работе.
    #
    # При loop.add_signal_handler() создастся коллбек для stop_event.set, который добавится
    # в очередь коллбеков при системном сигнале и отработает позже.
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            # loop.add_signal_handler() поддерживается только в Unix-системах (Linux, macOS)
            # и не реализован в Windows.
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            # В Windows add_signal_handler не реализован. Используется signal.signal, он вызывает
            # обработчик sig вне event loop, поэтому установка коллбека передается в loop через
            # call_soon_threadsafe.
            #
            # - signal.signal(sig, handler) - регистрация обработчика на системный сигнал,
            # применяется не стандартное поведение (вызовы исключения или завершение процесса), а
            # вызывается handler
            # - lambda *_: ... - handler, принимает неиспользуемые позиционные аргументы при его
            # вызове, передаются signum - числовой код сработавшего сигнала, frame - содержит
            # информацию о том, на какой строчке и в какой функции прервался код
            # - loop.call_soon_threadsafe(stop_event.set) — добавляет вызов stop_event.set в очередь
            #   коллбеков event loop и будит loop. Когда воркер ждёт таймер (asyncio.sleep),
            #   event loop спит на уровне ОС, чтобы не грузить процессор. Обычный call_soon только
            #   добавил бы задачу в очередь, и loop проспал бы остановку до конца таймера. А
            #   call_soon_threadsafe принудительно прерывает сон event loop, и сразу
            #   выполняется stop_event.set.
            signal.signal(sig, lambda *_: loop.call_soon_threadsafe(stop_event.set))

    flush_task = asyncio.create_task(
        run_periodically(flush_clicks, FLUSH_CLICKS_INTERVAL_SECONDS, name="flush_clicks")
    )
    logger.info("Воркер запущен, интервал переноса кликов: %s с", FLUSH_CLICKS_INTERVAL_SECONDS)

    try:
        # main() ждет установки флага True (остановки воркера). Пока флаг False (остановки
        # не было), run_periodically работает в цикле while True и периодически запускает корутину
        # flush_clicks и ждет ее выполнения.
        await stop_event.wait()
    finally:
        logger.info("Остановка воркера")

        # Фоновая задача использует БД и Redis, поэтому она останавливается перед закрытием пулов
        # соединений.
        # .cancel() отправляет команду остановки задачи, но не ждет остановки задачи.
        #
        # Метод .cancel() ставит внутри задачи пометку: при следующем await в таске вызвать
        # исключение asyncio.CancelledError.
        flush_task.cancel()

        # Ожидание завершение задачи. .suppress() ловит и игнорирует указанные исключения. Аналог:
        #
        # try:
        #     await flush_task
        # except asyncio.CancelledError:
        #     pass
        #
        with contextlib.suppress(asyncio.CancelledError):
            await flush_task

        # Последняя запись кликов в БД при остановке. Если запись не удастся, то клики
        # останутся в Redis и их запишет следующий запуск.
        try:
            await flush_clicks()
        except Exception:
            logger.warning(
                "Не удалось записать в БД клики по short URL при остановке воркера", exc_info=True
            )

        await redis_client.aclose()
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )
    asyncio.run(main())
