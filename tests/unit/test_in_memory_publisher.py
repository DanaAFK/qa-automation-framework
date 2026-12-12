import pytest

from app.events import OrderCreatedEvent
from app.messaging import InMemoryEventPublisher
from tests.async_utils import run_async

pytestmark = pytest.mark.unit


def test_publish_and_reset() -> None:
    publisher = InMemoryEventPublisher()
    event = OrderCreatedEvent(order_id=1, user_id=2, amount=100, currency="USD")

    run_async(publisher.publish(event))

    assert publisher.events == [event]

    publisher.reset()

    assert publisher.events == []
