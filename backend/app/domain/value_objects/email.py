from dataclasses import dataclass
from typing import ClassVar, final

from email_validator import EmailNotValidError, validate_email

from app.domain.exceptions import InvalidEmailError


@final
@dataclass(frozen=True, slots=True)
class Email:
    """
    Email пользователя. Хранится в нижнем регистре.

    Поля класса:
        MAX_LENGTH: ClassVar[int] - максимальная длина email

    Поля экземпляров:
        value: str - значение email
    """

    MAX_LENGTH: ClassVar[int] = 254

    value: str

    def __post_init__(self) -> None:
        if len(self.value) > self.MAX_LENGTH:
            raise InvalidEmailError(f"Длина email превышает {self.MAX_LENGTH} символов")

        try:
            # check_deliverability=False - без сетевых запросов в DNS, проверяется только формат
            # validate_email - валидирует и нормализует email, нормализованный результат
            # в result.normalized
            result = validate_email(self.value, check_deliverability=False)
        except EmailNotValidError as e:
            raise InvalidEmailError("Неверный формат email") from e

        # Используется object.__setattr__, так как датакласс с frozen=True,
        # его __setattr__ переопределен.
        object.__setattr__(self, "value", result.normalized.lower())

    def __str__(self) -> str:
        return self.value
