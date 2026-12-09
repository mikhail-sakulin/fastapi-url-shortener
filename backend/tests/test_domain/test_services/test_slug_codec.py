import pytest

from app.domain.exceptions import IdOutOfRangeError, InvalidSlugError
from app.domain.services.slug_codec import SlugCodec
from app.domain.value_objects.slug import Slug


KEY = b"test-key-0123456789"


@pytest.fixture
def codec() -> SlugCodec:
    """Кодек с тестовым ключом."""
    return SlugCodec(KEY)


class TestEncodeDecode:
    """Основные свойства кодека."""

    @pytest.mark.parametrize("id_", [0, 1, SlugCodec.MAX_ID - 1, SlugCodec.MAX_ID])
    def test_encode_and_decode_on_boundary_ids(self, codec: SlugCodec, id_: int) -> None:
        """decode(encode(id)) возвращает исходный id"""
        assert codec.decode(codec.encode(id_)) == id_

    @pytest.mark.parametrize("id_", [0, 1, 12345, SlugCodec.MAX_ID - 1, SlugCodec.MAX_ID])
    def test_slug_has_fixed_length(self, codec: SlugCodec, id_: int) -> None:
        """Slug всегда Slug.LENGTH символов, для любых id."""
        assert len(codec.encode(id_).value) == Slug.LENGTH

    def test_encode_is_deterministic(self, codec: SlugCodec) -> None:
        """Один и тот же id (при одинаковом ключе) дает один и тот же slug."""
        id_ = 100
        assert codec.encode(id_) == codec.encode(id_)

    def test_no_collisions_on_different_ids(self, codec: SlugCodec) -> None:
        """Разные id дают разные slug."""
        assert codec.encode(1) != codec.encode(2)

    def test_different_keys_give_different_slugs(self) -> None:
        """При разных ключах для одного и того же id получаются разные slug."""
        first = SlugCodec(b"first-key-0123456789")
        second = SlugCodec(b"second-key-0123456789")
        id_ = 12345
        assert first.encode(id_) != second.encode(id_)


class TestErrors:
    """Поведение кодека при невалидных входных данных."""

    @pytest.mark.parametrize("id_", [-1, SlugCodec.MAX_ID + 1])
    def test_encode_rejects_id_out_of_range(self, codec: SlugCodec, id_: int) -> None:
        """id за границами диапазона 0...MAX_ID кодировать нельзя."""
        with pytest.raises(IdOutOfRangeError):
            codec.encode(id_)

    def test_decode_rejects_slug_above_max_id(self, codec: SlugCodec) -> None:
        """Slug, который сервис выдать не мог, не декодируется."""
        with pytest.raises(InvalidSlugError):
            codec.decode(Slug("zzzzzz"))

    def test_key_shorter_than_16_bytes_is_rejected(self) -> None:
        """Слишком короткий ключ недопустим при создании кодека."""
        with pytest.raises(ValueError):
            SlugCodec(b"too-short")
