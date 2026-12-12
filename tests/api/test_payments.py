import allure
import pytest

from framework.api_client import OrdersApi, UsersApi
from framework.data_factory import order_payload, user_payload

pytestmark = [pytest.mark.api, pytest.mark.regression]


def _create_order(users_api: UsersApi, orders_api: OrdersApi) -> dict:
    user = users_api.create(user_payload()).json()
    response = orders_api.create(order_payload(user["id"]))
    assert response.status_code == 201, response.text
    return response.json()


@allure.feature("Payments")
@allure.story("Authorization")
@allure.title("A successful payment marks the order as paid")
def test_pay_success(users_api: UsersApi, orders_api: OrdersApi) -> None:
    order = _create_order(users_api, orders_api)

    response = orders_api.pay(order["id"], {"scenario": "success"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["payment_status"] == "paid"
    assert body["transaction_id"]
    assert body["status"] == "created"


@allure.feature("Payments")
@allure.story("Authorization")
@allure.title("A declined payment keeps the order but stores the decline")
def test_pay_declined(users_api: UsersApi, orders_api: OrdersApi) -> None:
    order = _create_order(users_api, orders_api)

    response = orders_api.pay(order["id"], {"scenario": "declined"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["payment_status"] == "declined"
    assert body["transaction_id"]


@allure.feature("Payments")
@allure.story("Failure handling")
@allure.title("A provider failure returns 502 and marks the payment as failed")
def test_pay_provider_error(users_api: UsersApi, orders_api: OrdersApi) -> None:
    order = _create_order(users_api, orders_api)

    response = orders_api.pay(order["id"], {"scenario": "error"})
    stored = orders_api.get(order["id"]).json()

    assert response.status_code == 502
    assert stored["payment_status"] == "failed"
    assert stored["transaction_id"] is None


@allure.feature("Payments")
@allure.story("Failure handling")
@allure.title("A provider timeout returns 502 and marks the payment as failed")
def test_pay_provider_timeout(users_api: UsersApi, orders_api: OrdersApi) -> None:
    order = _create_order(users_api, orders_api)

    response = orders_api.pay(order["id"], {"scenario": "timeout"})
    stored = orders_api.get(order["id"]).json()

    assert response.status_code == 502
    assert stored["payment_status"] == "failed"


@allure.feature("Payments")
@allure.story("Validation")
@allure.title("An unknown order cannot be paid")
def test_pay_unknown_order(orders_api: OrdersApi) -> None:
    response = orders_api.pay(999_999, {"scenario": "success"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


@allure.feature("Payments")
@allure.story("Idempotency")
@allure.title("An already paid order returns 409")
def test_pay_already_paid(users_api: UsersApi, orders_api: OrdersApi) -> None:
    order = _create_order(users_api, orders_api)
    orders_api.pay(order["id"], {"scenario": "success"})

    response = orders_api.pay(order["id"], {"scenario": "success"})

    assert response.status_code == 409
    assert response.json()["detail"] == "Order is already paid"
