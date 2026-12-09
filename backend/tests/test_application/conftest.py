import pytest

from tests.fakes import FakeUnitOfWork


@pytest.fixture
def uow() -> FakeUnitOfWork:
    """Возвращает fake Unit of Work, реализующий UnitOfWorkProtocol."""
    return FakeUnitOfWork()
