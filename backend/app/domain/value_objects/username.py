import re
from dataclasses import dataclass
from typing import ClassVar, final

from app.domain.exceptions import InvalidUsernameError


@final
@dataclass(frozen=True, slots=True)
class Username:
    """
    Имя пользователя. Не уникально, для входа не используется.

    Поля класса:
        MIN_LENGTH: ClassVar[int] - минимальная длина
        MAX_LENGTH: ClassVar[int] - максимальная длина

    Поля экземпляров:
        value: str - значение username
    """

    MIN_LENGTH: ClassVar[int] = 3
    MAX_LENGTH: ClassVar[int] = 32
    # \w - словесный символ: латинские буквы и буквы других языков, цифры и нижнее подчеркивание
    # {{ и }} - экранирование (в строке останется { и }), внутри указываются переменные в f-строке
    _PATTERN: ClassVar[re.Pattern[str]] = re.compile(rf"\w{{{MIN_LENGTH},{MAX_LENGTH}}}")

    value: str

    def __post_init__(self) -> None:
        if not self._PATTERN.fullmatch(self.value):
            raise InvalidUsernameError(
                f"username: от {self.MIN_LENGTH} до {self.MAX_LENGTH} символов, "
                "только буквы, цифры и _"
            )

    def __str__(self) -> str:
        return self.value
