import pytest

from app.domain.exceptions import InvalidOriginalUrlError
from app.domain.value_objects.original_url import OriginalUrl


# Префикс для построения URL
_PREFIX = "https://example.com/"


class TestOriginalUrlValid:
    """Валидация корректных original URL."""

    @pytest.mark.parametrize(
        "value",
        [
            "https://example.com",
            "http://example.com/path?a=1&b=2#fragment",
            "https://localhost:8000/x",
            "http://127.0.0.1",
        ],
    )
    def test_valid_url_is_accepted(self, value: str) -> None:
        assert OriginalUrl(value).value == value

    def test_url_of_max_length_is_accepted(self) -> None:
        value = _PREFIX + "a" * (OriginalUrl.MAX_LENGTH - len(_PREFIX))
        assert len(value) == OriginalUrl.MAX_LENGTH
        assert OriginalUrl(value).value == value


class TestOriginalUrlInvalid:
    """Валидация некорректных original URL."""

    def test_empty_is_rejected(self) -> None:
        with pytest.raises(InvalidOriginalUrlError):
            OriginalUrl("")

    def test_url_longer_than_max_length_is_rejected(self) -> None:
        """Длина MAX_LENGTH + 1 недопустима."""
        value = _PREFIX + "a" * (OriginalUrl.MAX_LENGTH - len(_PREFIX) + 1)
        with pytest.raises(InvalidOriginalUrlError):
            OriginalUrl(value)

    @pytest.mark.parametrize(
        "value",
        [
            "https://example.com ",
            "https://exa mple.com",
            "https://example.com/a\nb",
        ],
    )
    def test_whitespace_is_rejected(self, value: str) -> None:
        with pytest.raises(InvalidOriginalUrlError):
            OriginalUrl(value)

    @pytest.mark.parametrize(
        "value",
        [
            "ftp://example.com",
            "example.com",
            "//example.com",
        ],
    )
    def test_disallowed_scheme_is_rejected(self, value: str) -> None:
        """Разрешены только http и https."""
        with pytest.raises(InvalidOriginalUrlError):
            OriginalUrl(value)

    @pytest.mark.parametrize("value", ["https://", "http:///path"])
    def test_missing_host_is_rejected(self, value: str) -> None:
        with pytest.raises(InvalidOriginalUrlError):
            OriginalUrl(value)

    def test_malformed_url_is_rejected(self) -> None:
        """
        urlsplit бросает ValueError (перехватывается и вызывается InvalidOriginalUrlError)
        при неверном формате URL.
        """
        with pytest.raises(InvalidOriginalUrlError):
            OriginalUrl("https://[abc")


class TestOriginalUrlValueObject:
    """Свойства OriginalUrl."""

    def test_equal_by_value(self) -> None:
        assert OriginalUrl("https://example.com") == OriginalUrl("https://example.com")

    def test_str_returns_value(self) -> None:
        assert str(OriginalUrl("https://example.com")) == "https://example.com"
