import pytest

from app.repository import InMemoryOrderRepository
from app.schemas import OrderCreate
from framework.data_factory import order_payload

pytestmark = pytest.mark.unit


@pytest.fixture
def repository() -> InMemoryOrderRepository:
    return InMemoryOrderRepository()


def test_create_and_read(repository: InMemoryOrderRepository) -> None:
    payload = OrderCreate(**order_payload(1))

    order = repository.create(payload)

    assert order.status == "created"
    assert repository.get(order.id) == order
    assert repository.list() == [order]


def test_reset_clears_storage(repository: InMemoryOrderRepository) -> None:
    repository.create(OrderCreate(**order_payload(1)))

    repository.reset()

    assert repository.list() == []
