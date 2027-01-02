from datetime import UTC, datetime
from uuid import uuid4

from app.domain.entities.refresh_session import RefreshSession
from tests.fakes import FakeUnitOfWork


async def add_refresh_session(uow: FakeUnitOfWork, user_id: int) -> RefreshSession:
    """Создает закоммиченную refresh-сессию через fake uow."""
    refresh_session = RefreshSession(
        id=uuid4(),
        user_id=user_id,
        current_jti=uuid4(),
        ip="127.0.0.1",
        expires_at=datetime.now(UTC),
    )
    async with uow:
        await uow.refresh_sessions.add(refresh_session)
        await uow.commit()

    return refresh_session
