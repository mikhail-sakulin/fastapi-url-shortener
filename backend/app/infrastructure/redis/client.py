from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff

from app.config.redis import RedisSettings


def create_redis_client(
    settings: RedisSettings,
    *,
    socket_connect_timeout: float = 0.5,
    socket_timeout: float = 0.5,
) -> Redis:
    """
    Создает асинхронный клиент Redis с пулом соединений.

    Параметры socket_connect_timeout и socket_timeout передаются в функцию для
    их подмены в тестах при недоступном Redis.
    """
    return Redis(
        host=settings.host,
        port=settings.port,
        password=settings.password.get_secret_value(),
        db=settings.db,
        # Ответы приходят как str, а не bytes
        decode_responses=True,
        # Таймаут установки соединения
        socket_connect_timeout=socket_connect_timeout,
        # Таймаут ожидания ответа на команду
        socket_timeout=socket_timeout,
        # Проверка соединения перед выдачей его из пула, если оно
        # простаивало заданное число секунд.
        health_check_interval=30,
        # По умолчанию в redis-py (python библиотека redis) при ошибке связи с Redis
        # выполняются повторы с экспоненциальной паузой, повторы отключаются.
        retry=Retry(NoBackoff(), 0),
    )
