import aio_pika
import allure
import pytest

from app.config import get_settings
from app.events import OrderCreatedEvent
from app.messaging import EXCHANGE_NAME, ROUTING_KEY, RabbitMQEventPublisher
from tests.async_utils import run_async

pytestmark = [
    pytest.mark.mq,
    pytest.mark.skipif(not get_settings().rabbitmq_url, reason="RABBITMQ_URL is not configured"),
]


async def _publish_and_consume() -> OrderCreatedEvent:
    settings = get_settings()
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)

    async with connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(
            EXCHANGE_NAME,
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        queue = await channel.declare_queue("", exclusive=True)
        await queue.bind(exchange, routing_key=ROUTING_KEY)

        event = OrderCreatedEvent(order_id=42, user_id=7, amount=1499, currency="USD")
        await RabbitMQEventPublisher(settings.rabbitmq_url).publish(event)

        message = await queue.get(timeout=10, fail=False)
        assert message is not None
        async with message.process():
            return OrderCreatedEvent.model_validate_json(message.body)


@allure.feature("RabbitMQ")
@allure.story("Publisher")
@allure.title("order.created reaches the bound queue with the same payload")
def test_publisher_delivers_event() -> None:
    received = run_async(_publish_and_consume())

    assert received.event_type == "order.created"
    assert received.order_id == 42
    assert received.user_id == 7
    assert received.amount == 1499
