from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.username import Username
from app.infrastructure.db.models.user import UserModel


def to_entity(model: UserModel) -> User:
    """Преобразует ORM-модель в доменную сущность."""
    return User(
        id=model.id,
        username=Username(model.username),
        email=Email(model.email),
        password_hash=model.password_hash,
        created_at=model.created_at,
        registered_ip=model.registered_ip,
        last_login_at=model.last_login_at,
        last_login_ip=model.last_login_ip,
        is_deleted=model.is_deleted,
        deleted_at=model.deleted_at,
    )


def to_model(entity: User) -> UserModel:
    """Преобразует доменную сущность в ORM-модель."""
    return UserModel(
        id=entity.id,
        username=entity.username.value,
        email=entity.email.value,
        password_hash=entity.password_hash,
        created_at=entity.created_at,
        registered_ip=entity.registered_ip,
        last_login_at=entity.last_login_at,
        last_login_ip=entity.last_login_ip,
        is_deleted=entity.is_deleted,
        deleted_at=entity.deleted_at,
    )
