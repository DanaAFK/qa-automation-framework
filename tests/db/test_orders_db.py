import allure
import pytest
from sqlalchemy import select

from app.config import get_settings
from app.models import NotificationModel, OrderModel
from framework.api_client import OrdersApi, UsersApi
from framework.data_factory import order_payload, user_payload

pytestmark = [
    pytest.mark.db,
    pytest.mark.regression,
    pytest.mark.skipif(not get_settings().database_url, reason="DATABASE_URL is not configured"),
]


@allure.feature("Orders database")
@allure.story("Persistence")
@allure.title("A created order is stored in PostgreSQL")
def test_order_is_persisted(client, users_api: UsersApi, orders_api: OrdersApi) -> None:
    user = users_api.create(user_payload()).json()
    created = orders_api.create(order_payload(user["id"])).json()

    with client.app.state.session_factory() as session:
        row = session.scalar(select(OrderModel).where(OrderModel.id == created["id"]))

    assert row is not None
    assert row.user_id == user["id"]
    assert row.amount == created["amount"]
    assert row.status == "created"
    assert row.payment_status == "pending"
    assert row.transaction_id is None


@allure.feature("Orders database")
@allure.story("Cascade")
@allure.title("Deleting a user removes their orders")
def test_deleting_user_cascades_orders(
    client,
    users_api: UsersApi,
    orders_api: OrdersApi,
) -> None:
    user = users_api.create(user_payload()).json()
    order = orders_api.create(order_payload(user["id"])).json()

    response = users_api.delete(user["id"])

    with client.app.state.session_factory() as session:
        row = session.get(OrderModel, order["id"])

    assert response.status_code == 204
    assert row is None


@allure.feature("Orders database")
@allure.story("Notifications")
@allure.title("The notifications table is empty before the consumer runs")
def test_notifications_start_empty(client) -> None:
    with client.app.state.session_factory() as session:
        notifications = session.scalars(select(NotificationModel)).all()

    assert notifications == []


@allure.feature("Orders database")
@allure.story("Payments")
@allure.title("The payment status is persisted on the order")
def test_payment_status_is_persisted(
    client,
    users_api: UsersApi,
    orders_api: OrdersApi,
) -> None:
    user = users_api.create(user_payload()).json()
    order = orders_api.create(order_payload(user["id"])).json()

    response = orders_api.pay(order["id"], {"scenario": "success"})

    with client.app.state.session_factory() as session:
        row = session.get(OrderModel, order["id"])

    assert response.status_code == 200
    assert row is not None
    assert row.payment_status == "paid"
    assert row.transaction_id is not None
