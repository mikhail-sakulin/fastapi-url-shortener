import pytest

from app.application.exceptions import ShortUrlNotFoundError
from app.application.use_cases.create_short_url import CreateShortUrlUseCase
from app.application.use_cases.resolve_short_url import ResolveShortUrlUseCase
from app.domain.exceptions import InvalidSlugError
from app.domain.services.slug_codec import SlugCodec
from app.domain.value_objects.original_url import OriginalUrl
from tests.fakes import FakeUnitOfWork


class TestResolveShortUrl:
    async def test_return_original_url_of_created_link(
        self, uow: FakeUnitOfWork, slug_codec: SlugCodec
    ) -> None:
        """Созданная short URL возвращает нужный original url."""
        create_use_cases = CreateShortUrlUseCase(uow=uow, slug_codec=slug_codec)
        resolve_use_cases = ResolveShortUrlUseCase(uow=uow, slug_codec=slug_codec)

        raw_original_url = "https://example.com"
        client_ip = "203.0.113.1"

        slug_vo = await create_use_cases(raw_original_url=raw_original_url, client_ip=client_ip)
        original_url_value = await resolve_use_cases(slug_vo.value)

        assert original_url_value == OriginalUrl(value=raw_original_url)

    async def test_unknown_slug_raises_not_found(
        self, uow: FakeUnitOfWork, slug_codec: SlugCodec
    ) -> None:
        """
        Вызывается ShortUrlNotFoundError, если формат slug корректный,
        но записи с таким id не найдено.
        """
        resolve_use_cases = ResolveShortUrlUseCase(uow=uow, slug_codec=slug_codec)
        slug = slug_codec.encode(100)

        with pytest.raises(ShortUrlNotFoundError):
            await resolve_use_cases(slug.value)

    @pytest.mark.parametrize(
        "raw_slug",
        [
            "abc",
            "abc-ef",
            "zzzzzz",
        ],
    )
    async def test_invalid_slug_never_reaches_db(
        self, uow: FakeUnitOfWork, slug_codec: SlugCodec, raw_slug: str
    ) -> None:
        """Невалидный slug отклоняется до обращения к БД."""
        resolve_use_case = ResolveShortUrlUseCase(uow=uow, slug_codec=slug_codec)

        with pytest.raises(InvalidSlugError):
            await resolve_use_case(raw_slug)

        assert uow.entered_count == 0
