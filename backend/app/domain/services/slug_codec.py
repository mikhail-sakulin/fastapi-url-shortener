import hmac
import string
from typing import ClassVar, final

from app.domain.exceptions import IdOutOfRangeError, InvalidSlugError
from app.domain.value_objects.slug import Slug


# Алфавит Base62: 10 цифр + 26 заглавных + 26 строчных букв = 62 символа.
# Порядок символов нельзя менять, иначе выданные slug перестанут декодироваться.
_ALPHABET = string.digits + string.ascii_uppercase + string.ascii_lowercase
_BASE = len(_ALPHABET)
# Таблица: символ (Base62) -> числовое значение 0...61 (Base10).
_CHAR_TO_VALUE = {char: value for value, char in enumerate(_ALPHABET)}


@final
class SlugCodec:
    """
    Доменный сервис: биективное (нет коллизий) преобразование id <-> slug.

    id -> сеть Фейстеля 34 бита (17 + 17) -> 34-битное число -> slug 6 символов в Base62.

    Поля класса:
        HALF_BITS: ClassVar[int] - размер половины блока Фейстеля в битах
        MAX_ID: ClassVar[int] - максимальный id, который можно закодировать
        ROUNDS: ClassVar[int] - количество раундов Фейстеля

    Поля экземпляра:
        _key: секретный ключ
    """

    # Половина блока Фейстеля
    HALF_BITS: ClassVar[int] = 17
    # Размер блока Фейстеля = 2 * 17 = 34 (бит).
    # Максимальное число = 2^(2 * 17) - 1.
    MAX_ID: ClassVar[int] = (2 ** (2 * HALF_BITS)) - 1
    # Число раундов шифрования (перемешивания) битов в сети Фейстеля.
    ROUNDS: ClassVar[int] = 6
    # Побитовая маска из 17 единиц подряд (0b111...1).
    # Операция "число & маска" оставляет только младшие 17 бит, остальные обнуляет.
    _HALF_MASK: ClassVar[int] = (1 << HALF_BITS) - 1

    __slots__ = ("_key",)

    def __init__(self, key: bytes) -> None:
        # минимум 16 байт для защиты от перебора, стандартный минимум
        if len(key) < 16:
            raise ValueError("Ключ должен быть не короче 16 байт")
        self._key = key

    def encode(self, id_: int) -> Slug:
        """Преобразует id записи в slug."""
        if not 0 <= id_ <= self.MAX_ID:
            raise IdOutOfRangeError(f"id должен быть в диапазоне 0...{self.MAX_ID}")

        # id воспринимается как 34-битное число и делится на две половины по 17 бит.

        # left  - старшие 17 бит: сдвиг вправо на 17 отбрасывает младшие 17 бит.
        # left = 43 >> 3  →  0b101011 >> 3 = 0b101 (5)
        left = id_ >> self.HALF_BITS

        # right - младшие 17 бит: маска оставляет только их.
        # right = 43 & 7  →  0b101011 & 0b000111 = 0b011 (3)
        right = id_ & self._HALF_MASK

        # Один раунд Фейстеля за итерацию.
        # Схема раунда:
        #   новая right = старая left XOR F(старая right).
        #   новая left = старая right;
        #
        # XOR (^) - побитовое "исключающее ИЛИ": 1 ^ 1 = 0, 1 ^ 0 = 1, 0 ^ 1 = 1, 0 ^ 0 = 0.
        # Главное свойство: (a ^ b) ^ b = a, то есть повторный XOR с тем же значением
        # возвращает исходное число. На этом построена обратимость.
        #
        # Для каждого round_number задается разная функция F через метод ._round_function()
        # для лучшего перемешивания.
        for round_number in range(self.ROUNDS):
            new_right = left ^ self._round_function(right, round_number)
            left = right
            right = new_right

        # Склеивание двух половин в новое 34-битное число.
        # left сдвигается на 17 бит влево (старшая часть), right - младшая часть.
        # Числа объединяются через оператор | (побитовое или).
        scrambled_number = (left << self.HALF_BITS) | right

        # Перевод 34-битного числа в 6 символов Base62, создание slug как value object.
        return Slug(self._to_base62(scrambled_number))

    def decode(self, slug: Slug) -> int:
        """Преобразует slug обратно в id записи."""
        # Получение 34-битного числа из 6 символов Base62, формат slug валидируется в VO
        scrambled_number = self._from_base62(slug.value)

        # Всего slug 62^6 ≈ 56.8 млрд, выдается только 2^34 ≈ 17,2 млрд из-за сети Фейстеля.
        if scrambled_number > self.MAX_ID:
            raise InvalidSlugError("неверный slug")

        # Число делится на две части
        left = scrambled_number >> self.HALF_BITS
        right = scrambled_number & self._HALF_MASK

        # Раунды Фейстеля выполняются в обратном порядке.
        # Схема обратного раунда:
        #   новая left = старая right XOR F(старая left);
        #   новая right = старая left.
        #
        # Повторный XOR отменяет перемешивание и возвращает исходную половину:
        # (a ^ b) ^ b = a.
        for round_number in reversed(range(self.ROUNDS)):
            old_left = left
            left = right ^ self._round_function(left, round_number)
            right = old_left

        # Получение исходного id записи
        return (left << self.HALF_BITS) | right

    def _round_function(self, half: int, round_number: int) -> int:
        """
        Функция F для разных round_number сети Фейстеля для перемешиваний.

        Используется HMAC-SHA256 - это криптографическое перемешивание данных с использованием
        секретного ключа. С его помощью вычисляется хеш от половины числа (блока) и номера раунда с
        использованием секретного ключа, после чего 256-битный результат обрезается до 17 бит.
        """
        # Входные данные для хеша: 1 байт номера раунда + 3 байта половины блока.
        # Функция хеширования hmac работает только с сырыми байтами, числа переводятся в байты.
        # Для номера раунда выделяется 1 байт, bytes принимает список чисел от 0 до 255 (1 байт).
        # Для половины числа (17 бит) выделяется 3 байта, "big" - правило записи многобайтного
        # числа слева направо.
        data = bytes([round_number]) + half.to_bytes(3, "big")

        # HMAC-SHA256: хеш от data с примесью секретного ключа. Возвращает 32 байта (256 бит).
        # digest - принятое название результата работы хеш-функции.
        digest = hmac.digest(self._key, data, "sha256")

        # Первые 4 байта (32 бита) превращаются в число, от которого берутся младшие 17 бит,
        # побитовые операции возвращают int.
        return int.from_bytes(digest[:4], "big") & self._HALF_MASK

    @staticmethod
    def _to_base62(number: int) -> str:
        """Переводит число в строку из 6 символов Base62."""
        chars: list[str] = []

        # Всегда 6 итераций, потому что короткие числа должны дополняться
        # нулями слева.
        for _ in range(Slug.LENGTH):
            remainder = number % _BASE
            number = number // _BASE

            chars.append(_ALPHABET[remainder])

        # Символы задаются в обратном направлении (цифры в числе Base62 должны идти от
        # старших к младшим) и соединяются в строку.
        return "".join(reversed(chars))

    @staticmethod
    def _from_base62(text: str) -> int:
        """Переводит строку Base62 обратно в десятичное число."""
        number = 0

        for char in text:
            number = number * _BASE + _CHAR_TO_VALUE[char]

        return number
