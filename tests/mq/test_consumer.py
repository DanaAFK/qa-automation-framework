import allure
import pytest
from sqlalchemy import select

from app.config import get_settings
from app.consumer import handle_order_created
from app.events import OrderCreatedEvent
from app.models import NotificationModel
from framework.api_client import OrdersApi, UsersApi
from framework.data_factory import order_payload, user_payload
from tests.async_utils import run_async

pytestmark = [
    pytest.mark.mq,
    pytest.mark.regression,
    pytest.mark.skipif(not get_settings().database_url, reason="DATABASE_URL is not configured"),
]


@allure.feature("Order notifications")
@allure.story("Consumer")
@allure.title("The consumer creates a notification for a new event")
def test_consumer_creates_notification(
    client,
    users_api: UsersApi,
    orders_api: OrdersApi,
) -> None:
    user = users_api.create(user_payload()).json()
    order = orders_api.create(order_payload(user["id"])).json()
    event = OrderCreatedEvent(
        order_id=order["id"],
        user_id=user["id"],
        amount=order["amount"],
        currency=order["currency"],
    )

    with allure.step("Handle the event"):
        handled = run_async(handle_order_created(event, client.app.state.session_factory))

    with (
        allure.step("Verify a single notification"),
        client.app.state.session_factory() as session,
    ):
        notifications = session.scalars(select(NotificationModel)).all()

    assert handled is True
    assert len(notifications) == 1
    assert notifications[0].order_id == order["id"]
    assert notifications[0].event_id == event.event_id


@allure.feature("Order notifications")
@allure.story("Consumer")
@allure.title("The same event is processed only once")
def test_consumer_is_idempotent(client, users_api: UsersApi, orders_api: OrdersApi) -> None:
    user = users_api.create(user_payload()).json()
    order = orders_api.create(order_payload(user["id"])).json()
    event = OrderCreatedEvent(
        order_id=order["id"],
        user_id=user["id"],
        amount=order["amount"],
        currency=order["currency"],
    )

    first = run_async(handle_order_created(event, client.app.state.session_factory))
    second = run_async(handle_order_created(event, client.app.state.session_factory))

    assert first is True
    assert second is False


@allure.feature("Order notifications")
@allure.story("Consumer")
@allure.title("A second event for the same order is ignored")
def test_consumer_ignores_duplicate_order(
    client,
    users_api: UsersApi,
    orders_api: OrdersApi,
) -> None:
    user = users_api.create(user_payload()).json()
    order = orders_api.create(order_payload(user["id"])).json()
    first_event = OrderCreatedEvent(
        order_id=order["id"],
        user_id=user["id"],
        amount=order["amount"],
        currency=order["currency"],
    )
    second_event = OrderCreatedEvent(
        order_id=order["id"],
        user_id=user["id"],
        amount=order["amount"],
        currency=order["currency"],
    )

    first = run_async(handle_order_created(first_event, client.app.state.session_factory))
    second = run_async(handle_order_created(second_event, client.app.state.session_factory))

    assert first is True
    assert second is False
