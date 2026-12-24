from collections.abc import Awaitable
from typing import Final, cast, final

from redis.asyncio import Redis

from app.infrastructure.redis.click_counter import PENDING_CLICKS_KEY


# Хеш-таблица (временная) со статистикой переходов по ссылкам, которые сейчас записывается в БД:
# ключ - ID short URL, значение - число кликов. Существует только между
# take_pending и clear_taken_clicks.
FLUSHING_CLICKS_KEY: Final[str] = "clicks:flushing"


# Атомарный Lua-скрипт для извлечения пачки кликов перед записью в БД. Redis выполняет скрипт
# весь как одну команду, поэтому между операциями скрипта не потеряются новые клики.
#
# Redis однопоточный. Пока выполняется этот скрипт, другие операции от других клиентов в Redis
# выполняться не будут.
#
# Транзакция (атомарная пачка операций подряд) не используется, поскольку внутри транзакции Redis
# нельзя использовать if.
#
# Аргументы:
#   KEYS[1] - ключ временной хеш-таблицы кликов в обработке (clicks:flushing)
#   KEYS[2] - ключ основной хеш-таблицы накапливаемых кликов (clicks:pending)
#
# Логика работы:
# 1) Проверяется, существует ли временная хеш-таблица, оставшаяся с предыдущей обработки (например,
#    упала БД). Если ключ KEYS[1] существует, то возвращается его значение, клики копятся в
#    существующем KEYS[2] дальше.
# 2) Если никаких ключей нет, то возвращается пустой список.
# 3) Если KEYS[1] нет, а KEYS[2] есть, то "clicks:pending" переименовывается в "clicks:flushing"
#    (новые клики будут копиться в новом "clicks:pending") и возвращается содержимое
#    "clicks:flushing" в виде списка [id1, count1, id2, count2, ...].
#
# Синтаксис Lua и команды Redis:
# - KEYS[1], KEYS[2] — массив ключей, переданных из Python, индексация
#   массивов в Lua начинается с 1.
# - {} — пустая таблица в Lua; Redis превращает её в пустой список [].
# - redis.call('КОМАНДА', ...) - вызов команды Redis из Lua-скрипта:
#   - EXISTS key - существует ли ключ в Redis, возвращает 1 если да, 0 если нет.
#   - RENAME old_key new_key - атомарно переименовывает ключ, данные в новом, старый исчезает
#   - HGETALL key - читает хеш-таблицу и возвращает плоский список чередующихся
#     ключей и значений: [поле1, значение1, поле2, значение2, ...].
_TAKE_PENDING_SCRIPT: Final[str] = """
if redis.call('EXISTS', KEYS[1]) == 1 then
    return redis.call('HGETALL', KEYS[1])
end
if redis.call('EXISTS', KEYS[2]) == 0 then
    return {}
end
redis.call('RENAME', KEYS[2], KEYS[1])
return redis.call('HGETALL', KEYS[1])
"""


@final
class RedisPendingClicksStore:
    """
    Хранилище накопленных кликов по ссылкам (их подсчет) в Redis,
    реализует PendingClicksStoreProtocol.

    Работает с теми же данными, в которые RedisClickCounter пишет клики. Ошибки Redis
    не перехватываются, их обрабатывает воркер.

    При возврате накопленных переходов по ссылкам предварительно задается другое имя ключа
    FLUSHING_CLICKS_KEY, старый ключ PENDING_CLICKS_KEY перестает существовать. Новые переходы
    будут копиться в новой хеш-таблице, созданной снова по ключу PENDING_CLICKS_KEY.
    """

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def take_pending_clicks(self) -> dict[int, int]:
        """Возвращает словарь накопленных переходов: id short URL -> число переходов."""
        # Выполнение Lua-скрипта.
        #
        # self._redis.eval(script, число_ключей, *ключи_и_аргумент) - отправляет в Redis текст
        # Lua-скрипта на выполнение, в данном случае аргументы не передаются,
        # FLUSHING_CLICKS_KEY - KEYS[1], PENDING_CLICKS_KEY - KEYS[2].
        #
        # redis.eval(...) - возвращает Any | Awaitable[Any]. Поэтому через cast задается тип
        # возвращаемых данных именно для результата выполнения .eval(...). Для переменной raw
        # недостаточно задать тип list[str] без cast, так как mypy не будет уверен, что результат
        # .eval(...) будет Awaitable.
        raw = await cast(
            Awaitable[list[str]],
            self._redis.eval(_TAKE_PENDING_SCRIPT, 2, FLUSHING_CLICKS_KEY, PENDING_CLICKS_KEY),
        )

        # Из плоского списка задается словарь
        return {int(raw[i]): int(raw[i + 1]) for i in range(0, len(raw), 2)}

    async def clear_taken_clicks(self) -> None:
        """Удаляет накопленные клики из хранилища, выданные take_pending_clicks."""
        await self._redis.delete(FLUSHING_CLICKS_KEY)
