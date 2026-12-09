from dataclasses import FrozenInstanceError

import pytest

from app.domain.exceptions import InvalidSlugError
from app.domain.value_objects.slug import Slug


class TestSlugValidation:
    """Формат slug."""

    @pytest.mark.parametrize("value", ["abc123", "000000", "abcdef", "ABCDEF", "zzzzzz"])
    def test_valid_slug_is_accepted(self, value: str) -> None:
        """Корректные slug создаются без ошибок."""
        assert Slug(value).value == value

    @pytest.mark.parametrize(
        "value",
        [
            "",
            "abcde",
            "abcdefg",
            "abc-ef",
            "abc ef",
            "abcde\n",
            "абвгде",
        ],
    )
    def test_invalid_slug_is_rejected(self, value: str) -> None:
        """При неверном формате InvalidSlugError."""
        with pytest.raises(InvalidSlugError):
            Slug(value)


class TestSlugValueObject:
    """Свойства Slug."""

    def test_equal_by_value(self) -> None:
        """Два Slug с одним значением равны."""
        assert Slug("aB3x9Z") == Slug("aB3x9Z")

    def test_different_values_are_not_equal(self) -> None:
        assert Slug("aB3x9Z") != Slug("aB3x9z")

    def test_str_returns_value(self) -> None:
        assert str(Slug("aB3x9Z")) == "aB3x9Z"

    def test_is_immutable(self) -> None:
        """Slug неизменяем (frozen dataclass)."""
        slug = Slug("aB3x9Z")
        with pytest.raises(FrozenInstanceError):
            setattr(slug, "value", "000000")  # noqa: B010
