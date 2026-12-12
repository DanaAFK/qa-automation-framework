import allure
import pytest

from framework.api_client import OrdersApi, UsersApi
from framework.data_factory import order_payload, user_payload

pytestmark = [pytest.mark.ui, pytest.mark.regression]


def _create_user(users_api: UsersApi) -> dict:
    return users_api.create(user_payload()).json()


@allure.feature("Orders UI")
@allure.story("Page")
@allure.title("The orders page renders")
def test_ui_page_renders(client) -> None:
    response = client.get("/ui")

    assert response.status_code == 200
    assert "QA Automation Lab" in response.text


@allure.feature("Orders UI")
@allure.story("Create order")
@allure.title("The create-order form creates an order")
def test_create_order_form(client, users_api: UsersApi, orders_api: OrdersApi) -> None:
    user = _create_user(users_api)

    response = client.post(
        "/ui/orders",
        data={"user_id": user["id"], "amount": 1499},
        follow_redirects=False,
    )

    orders = orders_api.list().json()
    assert response.status_code == 303
    assert len(orders) == 1
    assert orders[0]["user_id"] == user["id"]


@allure.feature("Orders UI")
@allure.story("Payment")
@allure.title("The pay form updates the order")
def test_pay_order_form(client, users_api: UsersApi, orders_api: OrdersApi) -> None:
    user = _create_user(users_api)
    order = orders_api.create(order_payload(user["id"])).json()

    response = client.post(
        f"/ui/orders/{order['id']}/pay",
        data={"scenario": "success"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert orders_api.get(order["id"]).json()["payment_status"] == "paid"


@allure.feature("Orders UI")
@allure.story("Payment")
@allure.title("The pay form shows a provider error")
def test_pay_error_form(client, users_api: UsersApi, orders_api: OrdersApi) -> None:
    user = _create_user(users_api)
    order = orders_api.create(order_payload(user["id"])).json()

    response = client.post(
        f"/ui/orders/{order['id']}/pay",
        data={"scenario": "error"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert "error" in response.headers["location"]
    assert orders_api.get(order["id"]).json()["payment_status"] == "failed"


@allure.feature("Orders UI")
@allure.story("Validation")
@allure.title("An invalid amount is rejected by the form")
def test_invalid_amount_form(client, users_api: UsersApi) -> None:
    user = _create_user(users_api)

    response = client.post(
        "/ui/orders",
        data={"user_id": user["id"], "amount": 0},
    )

    assert response.status_code == 200
    assert "Amount must be positive" in response.text


@allure.feature("Orders UI")
@allure.story("Validation")
@allure.title("An unknown user is rejected by the form")
def test_create_order_unknown_user_form(client) -> None:
    response = client.post(
        "/ui/orders",
        data={"user_id": 999_999, "amount": 1499},
    )

    assert response.status_code == 200
    assert "User not found" in response.text


@allure.feature("Orders UI")
@allure.story("Payment")
@allure.title("An unknown order cannot be paid from the form")
def test_pay_unknown_order_form(client) -> None:
    response = client.post(
        "/ui/orders/999999/pay",
        data={"scenario": "success"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert "Order+not+found" in response.headers["location"]


@allure.feature("Orders UI")
@allure.story("Payment")
@allure.title("An already paid order is rejected by the form")
def test_pay_already_paid_form(client, users_api: UsersApi, orders_api: OrdersApi) -> None:
    user = _create_user(users_api)
    order = orders_api.create(order_payload(user["id"])).json()
    client.post(
        f"/ui/orders/{order['id']}/pay",
        data={"scenario": "success"},
        follow_redirects=False,
    )

    response = client.post(
        f"/ui/orders/{order['id']}/pay",
        data={"scenario": "success"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert "already+paid" in response.headers["location"]
