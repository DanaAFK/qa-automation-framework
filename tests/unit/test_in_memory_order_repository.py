import pytest

from app.repository import InMemoryOrderRepository, OrderNotFoundError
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


def test_mark_payment(repository: InMemoryOrderRepository) -> None:
    order = repository.create(OrderCreate(**order_payload(1)))

    updated = repository.mark_payment(order.id, "paid", "txn-1")

    assert updated.payment_status == "paid"
    assert updated.transaction_id == "txn-1"
    assert repository.get(order.id) == updated


def test_mark_payment_unknown_order(repository: InMemoryOrderRepository) -> None:
    with pytest.raises(OrderNotFoundError):
        repository.mark_payment(999_999, "paid", None)
