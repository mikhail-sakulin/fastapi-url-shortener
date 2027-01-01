from collections.abc import AsyncIterator

import pytest
from redis.asyncio import Redis
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.config import get_settings
from app.domain.services.slug_codec import SlugCodec
from app.infrastructure.db.session import create_app_async_engine
from app.infrastructure.redis.client import create_redis_client
from app.infrastructure.security.token_service import JwtTokenService
from tests.utils.db_utils import check_is_test_db_name, execute_admin_sql, run_migrations
from tests.utils.redis_utils import redis_db_for_worker


# Ключ для slug только для тестов, должен быть не короче 16 байт
TEST_SLUG_KEY = b"test-key-0123456789"

# Ключ для JWT для тестов, должен быть не короче 32 байт
TEST_JWT_KEY = "test-jwt-key-not-secret-test-jwt-key"


@pytest.fixture(scope="session")
def test_db_url(worker_id: str) -> URL:
    """
    URL тестовой БД текущего процесса.

    worker_id предоставляет pytest-xdist: "gw0", "gw1", ... или "master" без xdist.
    Хост, пользователь и пароль берутся из настроек приложения (.env-файла).
    """
    dev_url: URL = get_settings().database.url
    name = check_is_test_db_name(f"test_{dev_url.database}_{worker_id}")
    # dev_url: URL - объект неизменяем, метод .set() возвращает копию объекта с измененными данными,
    # в данном случае с новым именем тестовой БД.
    return dev_url.set(database=name)


@pytest.fixture(scope="session")
async def test_database(test_db_url: URL) -> AsyncIterator[URL]:
    """Создает тестовую БД с миграциями, после всех тестов процесса удаляет ее."""
    name = check_is_test_db_name(test_db_url.database)
    # К БД, которая создается или удаляется, подключиться нельзя, поэтому используется служебная
    # БД postgres.
    admin_url = test_db_url.set(database="postgres")

    # FORCE закрывает оставшиеся соединения к БД перед ее удалением. Для случая,
    # если предыдущий прогон тестов упал и БД осталась.
    drop_sql = f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'
    create_sql = f'CREATE DATABASE "{name}"'
    await execute_admin_sql(admin_url, drop_sql)
    await execute_admin_sql(admin_url, create_sql)
    try:
        run_migrations(name)
        yield test_db_url
    finally:
        await execute_admin_sql(admin_url, drop_sql)


@pytest.fixture(scope="session")
async def engine(test_database: URL) -> AsyncIterator[AsyncEngine]:
    """Engine тестовой БД, один на каждый процесс."""
    async_engine = create_app_async_engine(test_database)
    yield async_engine
    await async_engine.dispose()


@pytest.fixture
async def session_factory(engine: AsyncEngine) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """
    Фабрика сессий, все изменения которых откатываются после каждого теста.

    Создается соединение, которое открывает транзакцию. Сессия привязывается к этому соединению.
    Сессия при начале своей транзакции (внутренней) при первом обращении к БД создаст savepoint,
    commit() внутри сессии освободит savepoint (изменения из savepoint попадут в саму транзакцию).
    В конце теста выполняется ROLLBACK, откатывая все изменения.
    """
    async with engine.connect() as connection:
        outer_transaction = await connection.begin()
        factory = async_sessionmaker(
            # Сессии привязываются не к engine, а к соединению. Все сессии одного теста будут
            # использовать одно соединение.
            bind=connection,
            # Начало транзакции при первом обращении к БД в сессии создаст savepoint во внешней
            # транзакции, тесты при коммите будут только освобождать savepoint.
            # session.commit()   -> RELEASE SAVEPOINT, внешняя транзакция остаётся открытой
            # session.rollback() -> ROLLBACK TO SAVEPOINT, откатывается только работа сессии после
            # ее последнего коммита
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )
        try:
            yield factory
        finally:
            await outer_transaction.rollback()


@pytest.fixture
def slug_codec() -> SlugCodec:
    """Кодек с тестовым ключом."""
    return SlugCodec(TEST_SLUG_KEY)


@pytest.fixture
def token_service() -> JwtTokenService:
    """Сервис токенов с тестовым ключом."""
    return JwtTokenService(TEST_JWT_KEY, access_ttl_seconds=60, refresh_ttl_seconds=60)


@pytest.fixture(scope="session")
async def redis_client(worker_id: str) -> AsyncIterator[Redis]:
    """
    Клиент Redis для тестов, один свой для каждого процесс.

    Каждый воркер xdist работает со своей логической БД Redis.
    """
    # Создается копия объекта с настройками с измененным полем
    settings = get_settings().redis.model_copy(update={"db": redis_db_for_worker(worker_id)})
    client = create_redis_client(settings)
    try:
        yield client
    finally:
        await client.aclose()


@pytest.fixture
async def clean_redis_client(redis_client: Redis) -> AsyncIterator[Redis]:
    """
    Клиент Redis с очисткой до и после теста, откатов транзакций, как в БД, в Redis нет.

    Команды в транзакции в Redis выполняются изолированно - подряд без пауз,
    другой клиент не может вклиниться. Но при ошибке отката выполнившихся команд нет.
    Атомарность для изолированности есть, но атомарности для отката изменений нет.
    Параллельного выполнения транзакций в Redis нет.
    """
    await redis_client.flushdb()
    yield redis_client
    await redis_client.flushdb()
