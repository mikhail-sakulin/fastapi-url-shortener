from collections.abc import Callable
from typing import Final, final

from app.application.interfaces.uow import UnitOfWorkProtocol


@final
class MaxIdTracker:
    """
    Хранит в памяти процесса копию максимального id short URL.

    Отсеивает заведомо несуществующие ID без обращения к БД и кешу. Max ID берется из БД,
    значение в ОП процесса до следующего обновления будет отставать, поэтому используется
    запас MAX_ID_BUFFER.

    Поля класса:
        MAX_ID_BUFFER: Final[int] - запас по ID short URL над известным максимумом для
                                    защиты рассинхрона БД и кеша
    """

    MAX_ID_BUFFER: Final[int] = 1000

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWorkProtocol],
    ) -> None:
        self._uow_factory = uow_factory
        self._max_id: int | None = None

    async def refresh(self) -> None:
        """
        Читает max id из БД и обновляет значение в ОП.

        Ошибки БД не обрабатываются, при исключении значение остается,
        вызывающий код должен обработать его сам.
        """
        async with self._uow_factory() as uow:
            max_id = await uow.short_urls.get_max_id()

        # При пустой таблице задается 0
        self._max_id = 0 if max_id is None else max_id

    def update_to_max(self, new_id: int) -> None:
        """
        Обновляет значение до new_id при создании short URL, если оно больше текущего максимума.
        """
        if self._max_id is None or new_id > self._max_id:
            self._max_id = new_id

    def can_exist(self, short_url_id: int) -> bool:
        """Может ли переданный id существовать."""
        if self._max_id is None:
            return True
        return short_url_id <= self._max_id + self.MAX_ID_BUFFER
