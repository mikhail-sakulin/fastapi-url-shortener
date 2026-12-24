from app.domain.entities.short_url import ShortUrl
from app.domain.value_objects.original_url import OriginalUrl
from app.infrastructure.db.models.short_url import ShortUrlModel


def to_entity(model: ShortUrlModel) -> ShortUrl:
    """Преобразует ORM-модель в доменную сущность."""
    return ShortUrl(
        id=model.id,
        original_url=OriginalUrl(model.original_url),
        created_at=model.created_at,
        state_ip=model.state_ip,
        last_accessed_at=model.last_accessed_at,
        clicks_count=model.clicks_count,
    )


def to_model(entity: ShortUrl) -> ShortUrlModel:
    """Преобразует доменную сущность в ORM-модель."""
    return ShortUrlModel(
        id=entity.id,
        original_url=entity.original_url.value,
        created_at=entity.created_at,
        state_ip=entity.state_ip,
        last_accessed_at=entity.last_accessed_at,
        clicks_count=entity.clicks_count,
    )
