from typing import Protocol


class PasswordBlocklistProtocol(Protocol):
    """Протокол списка запрещенных (распространенных) паролей."""

    def is_blocked(self, password: str) -> bool:
        """
        Проверяет, находится ли переданный пароль в списке запрещенных,
        регистр букв не учитывается.
        """
        ...
