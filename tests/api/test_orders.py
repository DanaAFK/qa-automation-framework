import allure
import pytest

from app.messaging import InMemoryEventPublisher
from framework.api_client import OrdersApi, UsersApi
from framework.data_factory import order_payload, user_payload

pytestmark = [pytest.mark.api, pytest.mark.regression]


def _create_user(users_api: UsersApi) -> dict:
    response = users_api.create(user_payload())
    assert response.status_code == 201, response.text
    return response.json()


@allure.feature("Orders API")
@allure.story("Create order")
@allure.title("A valid order is created and order.created is published")
def test_create_order(users_api: UsersApi, orders_api: OrdersApi, client) -> None:
    user = _create_user(users_api)
    payload = order_payload(user["id"])

    with allure.step("POST a valid order"):
        response = orders_api.create(payload)

    with allure.step("Verify the response"):
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["user_id"] == user["id"]
        assert body["amount"] == payload["amount"]
        assert body["currency"] == "USD"
        assert body["status"] == "created"
        assert body["payment_status"] == "pending"
        assert body["transaction_id"] is None
        assert response.headers["Location"] == f"/api/v1/orders/{body['id']}"

    with allure.step("Verify the published event"):
        publisher = client.app.state.event_publisher
        if isinstance(publisher, InMemoryEventPublisher):
            assert len(publisher.events) == 1
            event = publisher.events[0]
            assert event.event_type == "order.created"
            assert event.order_id == body["id"]
            assert event.user_id == user["id"]
            assert event.amount == payload["amount"]


@allure.feature("Orders API")
@allure.story("Create order")
@allure.title("An order for an unknown user returns 404")
def test_create_order_unknown_user(orders_api: OrdersApi) -> None:
    response = orders_api.create(order_payload(999_999))

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


@allure.feature("Orders API")
@allure.story("Create order")
@allure.title("A rejected order does not publish an event")
def test_rejected_order_does_not_publish(
    users_api: UsersApi,
    orders_api: OrdersApi,
    client,
) -> None:
    user = _create_user(users_api)
    publisher = client.app.state.event_publisher
    before = len(publisher.events) if isinstance(publisher, InMemoryEventPublisher) else 0

    response = orders_api.create(order_payload(user["id"], amount=0))

    assert response.status_code == 422
    if isinstance(publisher, InMemoryEventPublisher):
        assert len(publisher.events) == before


@allure.feature("Orders API")
@allure.story("Validation")
@allure.title("A non-positive amount is rejected with 422")
@pytest.mark.parametrize("amount", [0, -1])
def test_create_order_invalid_amount(
    users_api: UsersApi,
    orders_api: OrdersApi,
    amount: int,
) -> None:
    user = _create_user(users_api)

    response = orders_api.create(order_payload(user["id"], amount=amount))

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "amount"


@allure.feature("Orders API")
@allure.story("Read order")
@allure.title("A created order is readable by id")
def test_get_order(users_api: UsersApi, orders_api: OrdersApi) -> None:
    user = _create_user(users_api)
    created = orders_api.create(order_payload(user["id"])).json()

    response = orders_api.get(created["id"])

    assert response.status_code == 200
    assert response.json() == created


@allure.feature("Orders API")
@allure.story("Read order")
@allure.title("An unknown order id returns 404")
def test_get_unknown_order(orders_api: OrdersApi) -> None:
    response = orders_api.get(999_999)

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


@allure.feature("Orders API")
@allure.story("List orders")
@allure.title("Orders are listed in insertion order")
def test_list_orders(users_api: UsersApi, orders_api: OrdersApi) -> None:
    user = _create_user(users_api)
    first = orders_api.create(order_payload(user["id"])).json()
    second = orders_api.create(order_payload(user["id"])).json()

    response = orders_api.list()

    assert response.status_code == 200
    assert [order["id"] for order in response.json()] == [first["id"], second["id"]]
