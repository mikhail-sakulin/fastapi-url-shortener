from dataclasses import dataclass, field
from typing import ClassVar, final

from app.domain.exceptions import InvalidPasswordError


@final
@dataclass(frozen=True, slots=True)
class Password:
    """
    Пароль пользователя в открытом виде, в БД не сохраняется.

    Поля класса:
        MIN_LENGTH: ClassVar[int] - минимальная длина
        MAX_LENGTH: ClassVar[int] - максимальная длина

    Поля экземпляров:
        value: str - значение пароля
    """

    MIN_LENGTH: ClassVar[int] = 8
    MAX_LENGTH: ClassVar[int] = 128

    value: str = field(repr=False)

    def __post_init__(self) -> None:
        if not self.MIN_LENGTH <= len(self.value) <= self.MAX_LENGTH:
            raise InvalidPasswordError(
                f"Длина пароля от {self.MIN_LENGTH} до {self.MAX_LENGTH} символов"
            )

        if self.value.isdigit():
            raise InvalidPasswordError("Пароль не может состоять только из цифр")

        if self.value.isalpha():
            raise InvalidPasswordError("Пароль не может состоять только из букв")
