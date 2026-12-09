from sqlalchemy import URL
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def create_app_async_engine(url: URL) -> AsyncEngine:
    """
    Создает асинхронный engine с пулом соединений.
    """
    # pool_pre_ping проверяет соединение перед выдачей из пула, нужно
    # при перезапуске БД или разрыве соединения
    return create_async_engine(url, pool_pre_ping=True)


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Создает фабрику сессий, связанную с engine."""
    # При expire_on_commit=False после коммита значения в ORM-объектах не сбрасываются.
    # Без этого в async-сессии вызовется MissingGreenlet при обращении к ним после коммита,
    # так как ленивая подгрузка значений из БД невозможна при async, так как обращение к атрибуту
    # в python не может встать на паузу, это синхронная операция.
    return async_sessionmaker(engine, expire_on_commit=False)
