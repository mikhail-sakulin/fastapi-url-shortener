from app.application.interfaces.password_blocklist import PasswordBlocklistProtocol
from app.domain.exceptions import InvalidPasswordError
from app.domain.value_objects.password import Password


def validate_new_password(raw_password: str, blocklist: PasswordBlocklistProtocol) -> Password:
    """
    Проверяет задаваемый пароль: формат и отсутствие в списке запрещенных (распространенных).

    Raises:
        InvalidPasswordError: если пароль невалиден или слишком распространен.
    """
    # Валидация формата пароля
    password_vo = Password(raw_password)

    if blocklist.is_blocked(password_vo.value):
        raise InvalidPasswordError("Пароль слишком распространен")

    return password_vo
