from datetime import UTC, datetime

from app.domain.entities.short_url import ShortUrl
from app.domain.value_objects.original_url import OriginalUrl


def _make_short_url() -> ShortUrl:
    return ShortUrl(original_url=OriginalUrl("https://example.com"), state_ip="127.0.0.1")


class TestShortUrlDefaults:
    """Некоторые поля ShortUrl заполняются автоматически."""

    def test_created_at_is_current_time_in_utc(self) -> None:
        """created_at задается с текущим временем, часовой пояс UTC."""
        before = datetime.now(UTC)
        short_url = _make_short_url()
        after = datetime.now(UTC)

        assert short_url.created_at.tzinfo is not None
        assert before <= short_url.created_at <= after
