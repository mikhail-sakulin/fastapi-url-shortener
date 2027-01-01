import os
import re
import subprocess
import sys
from pathlib import Path

from sqlalchemy import URL, text
from sqlalchemy.ext.asyncio import create_async_engine


# backend/tests/utils/db_utils.py -> backend/tests/utils (parents[0]) -> ... -> backend (parents[2])
# Alembic запускается из backend, там лежит alembic.ini.
BACKEND_DIR = Path(__file__).resolve().parents[2]

# Регулярка для валидации имени БД (защита от SQL-инъекций), так как оно вставляется в
# SQL напрямую, без передачи отдельным параметром.
_SAFE_DB_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def check_is_test_db_name(name: str | None) -> str:
    """Имя БД должно соответствовать регулярке и начинаться с "test_"."""
    if name is None or not _SAFE_DB_NAME.fullmatch(name) or not name.startswith("test_"):
        raise RuntimeError(f"Недопустимое имя тестовой БД: {name!r}")
    return name


async def execute_admin_sql(admin_url: URL, sql: str) -> None:
    """
    Выполняет команду уровня сервера (CREATE/DROP DATABASE) в служебной БД "postgres".

    Служебная БД - это системная база данных, которая создаётся автоматически при установке СУБД,
    служит точкой входа для управления сервером СУБД.
    """
    # AUTOCOMMIT: драйвер БД на python не отправляет BEGIN, поэтому каждая команда выполняется
    # сервером как отдельная неявная транзакция (PostgreSQL сам оборачивает) и коммитится сразу.
    # Обязателен при CREATE/DROP DATABASE: их нельзя запускать внутри блока транзакции, по умолчанию
    # SQLAlchemy открывает явную транзакцию при первом запросе.
    admin_engine = create_async_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        async with admin_engine.connect() as connection:
            await connection.execute(text(sql))
    finally:
        await admin_engine.dispose()


def run_migrations(db_name: str) -> None:
    """
    Применяет миграции к БД db_name командой "alembic upgrade head" в отдельном процессе.

    env.py берет настройки из get_settings(), но подмена значения переменной окружения POSTGRES_DB
    приоритетнее значения из .env-файла, поэтому миграции попадают в тестовую БД.
    """
    # Запуск Alembic как внешней команды в дочернем процессе
    result = subprocess.run(
        # Список аргументов команды.
        # sys.executable - путь к текущему интерпретатору Python
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        # Рабочая директория, откуда запускается команда
        cwd=BACKEND_DIR,
        # Переменные окружения для дочернего процесса
        env={**os.environ, "POSTGRES_DB": db_name},
        # Перехватывать stdout и stderr в объект result, а не печатать их сразу в консоль
        capture_output=True,
        # Декодировать перехваченный вывод из bytes в Python-строки
        text=True,
        # Замена символов не в кодировке UTF-8 на символ "�", чтобы Python не упал с ошибкой
        errors="replace",
        # Не выбрасывать исключение CalledProcessError при коде возврата != 0
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Миграции не применились:\n{result.stdout}\n{result.stderr}")
