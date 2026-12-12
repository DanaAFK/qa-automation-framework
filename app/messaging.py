from typing import Protocol

import aio_pika

from app.events import OrderCreatedEvent

EXCHANGE_NAME = "orders"
ROUTING_KEY = "order.created"


class EventPublisher(Protocol):
    async def publish(self, event: OrderCreatedEvent) -> None: ...


class InMemoryEventPublisher:
    """Deterministic publisher for tests and local runs without RabbitMQ."""

    def __init__(self) -> None:
        self.events: list[OrderCreatedEvent] = []

    async def publish(self, event: OrderCreatedEvent) -> None:
        self.events.append(event)

    def reset(self) -> None:
        self.events.clear()


class RabbitMQEventPublisher:
    def __init__(self, url: str) -> None:
        self._url = url

    async def publish(self, event: OrderCreatedEvent) -> None:
        connection = await aio_pika.connect_robust(self._url)
        async with connection:
            channel = await connection.channel()
            exchange = await channel.declare_exchange(
                EXCHANGE_NAME,
                aio_pika.ExchangeType.TOPIC,
                durable=True,
            )
            message = aio_pika.Message(
                body=event.model_dump_json().encode(),
                content_type="application/json",
                message_id=event.event_id,
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            await exchange.publish(message, routing_key=ROUTING_KEY)


in_memory_publisher = InMemoryEventPublisher()
