from pathlib import Path
from typing import Final, final


# Путь к файлу с запрещенными (распространенными) паролями.
COMMON_PASSWORDS_PATH: Final = Path(__file__).parent / "common_passwords.txt"


@final
class FilePasswordBlocklist:
    """
    Список распространенных паролей из файла, реализует PasswordBlocklistProtocol.

    Файл читается один раз при создании экземпляра, требует по одному паролю в строке.
    """

    def __init__(self, path: Path = COMMON_PASSWORDS_PATH) -> None:
        # - path.read_text(encoding="utf-8") - открывает файл, читает его содержимое - создает
        #   одну строку str и закрывает файл.
        # - str.splitlines() - стандартный метод, возвращает list[str], строка делится на список
        #   строк по символам переноса строки.
        lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())

        # Пароли приводятся к нижнему регистру, строки с комментариями игнорируются
        self._passwords = frozenset(
            line.lower() for line in lines if line and not line.startswith("#")
        )

        # Пустой список паролей недопустим
        if not self._passwords:
            raise ValueError(f"Список паролей пуст: {path}")

    def is_blocked(self, password: str) -> bool:
        """
        Проверяет, находится ли переданный пароль в списке запрещенных,
        регистр букв не учитывается.
        """
        return password.lower() in self._passwords
