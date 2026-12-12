import asyncio

import aio_pika
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.db import build_engine, build_session_factory
from app.events import OrderCreatedEvent
from app.messaging import EXCHANGE_NAME, ROUTING_KEY
from app.models import NotificationModel

QUEUE_NAME = "notifications"


async def handle_order_created(
    event: OrderCreatedEvent,
    session_factory: sessionmaker[Session],
) -> bool:
    """Persist a notification once per event.

    Returns False when the event was already processed. The unique indexes on
    event_id and order_id make the consumer idempotent.
    """
    with session_factory() as session:
        existing = session.scalar(
            select(NotificationModel).where(NotificationModel.event_id == event.event_id)
        )
        if existing is not None:
            return False

        session.add(
            NotificationModel(
                order_id=event.order_id,
                event_id=event.event_id,
                message=f"Order {event.order_id} created",
            )
        )
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            return False
    return True


async def consume() -> None:
    settings = get_settings()
    if not settings.database_url or not settings.rabbitmq_url:
        raise RuntimeError("DATABASE_URL and RABBITMQ_URL are required to run the consumer")

    engine = build_engine(settings.database_url)
    session_factory = build_session_factory(engine)

    try:
        connection = await aio_pika.connect_robust(settings.rabbitmq_url)
        async with connection:
            channel = await connection.channel()
            await channel.set_qos(prefetch_count=10)

            exchange = await channel.declare_exchange(
                EXCHANGE_NAME,
                aio_pika.ExchangeType.TOPIC,
                durable=True,
            )
            queue = await channel.declare_queue(QUEUE_NAME, durable=True)
            await queue.bind(exchange, routing_key=ROUTING_KEY)

            async with queue.iterator() as messages:
                async for message in messages:
                    async with message.process():
                        event = OrderCreatedEvent.model_validate_json(message.body)
                        await handle_order_created(event, session_factory)
    finally:
        engine.dispose()


def main() -> None:
    asyncio.run(consume())


if __name__ == "__main__":
    main()
