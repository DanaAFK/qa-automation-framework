import allure
import httpx
import pytest
from playwright.sync_api import expect

from pages.orders_page import OrdersPage

pytestmark = [pytest.mark.ui, pytest.mark.regression]


def _create_order_via_ui(
    orders_page: OrdersPage,
    live_server: str,
    user_id: int,
    amount: int = 1499,
) -> dict:
    orders_page.open()
    orders_page.create_order(user_id, amount)
    orders = httpx.get(f"{live_server}/api/v1/orders", timeout=5).json()
    return orders[-1]


@allure.feature("Orders UI")
@allure.story("Create order")
@allure.title("A user creates an order through the browser")
def test_create_order_via_ui(orders_page: OrdersPage, live_server: str, seeded_user: dict) -> None:
    order = _create_order_via_ui(orders_page, live_server, seeded_user["id"])

    expect(orders_page.rows).to_have_count(1)
    expect(orders_page.row(order["id"])).to_be_visible()
    expect(orders_page.status(order["id"])).to_have_text("pending")


@allure.feature("Orders UI")
@allure.story("Payment")
@allure.title("A successful payment is shown in the browser")
def test_pay_success_via_ui(orders_page: OrdersPage, live_server: str, seeded_user: dict) -> None:
    order = _create_order_via_ui(orders_page, live_server, seeded_user["id"])

    orders_page.pay(order["id"], "success")

    expect(orders_page.status(order["id"])).to_have_text("paid")


@allure.feature("Orders UI")
@allure.story("Payment")
@allure.title("A declined payment is shown in the browser")
def test_pay_declined_via_ui(orders_page: OrdersPage, live_server: str, seeded_user: dict) -> None:
    order = _create_order_via_ui(orders_page, live_server, seeded_user["id"])

    orders_page.pay(order["id"], "declined")

    expect(orders_page.status(order["id"])).to_have_text("declined")


@allure.feature("Orders UI")
@allure.story("Payment")
@allure.title("A provider error is shown and the payment is marked failed")
def test_payment_error_via_ui(
    orders_page: OrdersPage,
    live_server: str,
    seeded_user: dict,
) -> None:
    order = _create_order_via_ui(orders_page, live_server, seeded_user["id"])

    orders_page.pay(order["id"], "error")

    expect(orders_page.error).to_contain_text("Payment provider is unavailable")
    expect(orders_page.status(order["id"])).to_have_text("failed")
