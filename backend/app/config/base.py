from pydantic_settings import BaseSettings, SettingsConfigDict


class EnvSettings(BaseSettings):
    """Базовый класс настроек: общие правила чтения переменных окружения."""

    # model_config объединяются при наследовании
    model_config = SettingsConfigDict(
        # Отсутствующий файл игнорируется, в контейнере переменные окружения задаются
        # Docker Compose.
        env_file="../.env.test",
        env_file_encoding="utf-8",
        # При "ignore" переменные других настроек, не описанные в классе настроек,
        # не вызывают исключения.
        # Значение "ignore" обязательно, иначе при создании экземпляров (родительского и
        # дочерних классов) вызовется исключение, так как в .env-файле переменные
        # других групп настроек для всех классов.
        extra="ignore",
    )
