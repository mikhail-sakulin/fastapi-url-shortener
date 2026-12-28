import asyncio
from typing import final

from pwdlib import PasswordHash


@final
class Argon2PasswordHasher:
    """
    Хеширование и проверка паролей алгоритмом Argon2id из библиотеки pwdlib.

    Реализует PasswordHasherProtocol.

    Для защиты от перебора паролей при известном хеше алгоритм Argon2id реализован так, чтобы
    один расчёт хеша длился 50–150 миллисекунд и грузил CPU и ОП. Поэтому хеширование выполняется
    в отдельном потоке.
    """

    def __init__(self) -> None:
        # recommended() - создает PasswordHash с Argon2id и рекомендуемыми библиотекой параметрами
        self._password_hasher = PasswordHash.recommended()

    async def hash(self, password: str) -> str:
        """
        Возвращает хеш пароля. Соль генерируется случайно и входит в строку хеша.

        Хеш вида: $argon2id$v=19$m=65536,t=3,p=4$<соль>$<хеш>
        (алгоритм, версия, параметры памяти/времени, случайная соль, хеш).
        """
        return await asyncio.to_thread(self._password_hasher.hash, password)

    async def verify_and_update(self, password: str, password_hash: str) -> tuple[bool, str | None]:
        """
        Сверяет пароль с хешем, при устаревших параметрах хеширования (если в _password_hasher
        параметры отличаются от параметров переданного хеша) возвращает новый хеш.
        """
        return await asyncio.to_thread(
            self._password_hasher.verify_and_update, password, password_hash
        )
