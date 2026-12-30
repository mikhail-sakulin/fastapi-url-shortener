from app.domain.entities.refresh_session import RefreshSession
from app.infrastructure.db.models.refresh_session import RefreshSessionModel


def to_entity(model: RefreshSessionModel) -> RefreshSession:
    """Преобразует ORM-модель в доменную сущность."""
    return RefreshSession(
        id=model.id,
        user_id=model.user_id,
        current_jti=model.current_jti,
        ip=model.ip,
        expires_at=model.expires_at,
        created_at=model.created_at,
        last_used_at=model.last_used_at,
    )


def to_model(entity: RefreshSession) -> RefreshSessionModel:
    """Преобразует доменную сущность в ORM-модель."""
    return RefreshSessionModel(
        id=entity.id,
        user_id=entity.user_id,
        current_jti=entity.current_jti,
        ip=entity.ip,
        expires_at=entity.expires_at,
        created_at=entity.created_at,
        last_used_at=entity.last_used_at,
    )
