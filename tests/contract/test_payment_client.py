import json
from datetime import UTC, datetime

import allure
import httpx
import pytest

from app.config import get_settings
from app.payments import HttpPaymentClient, PaymentProviderError
from app.schemas import OrderRead
from tests.async_utils import run_async

pytestmark = [
    pytest.mark.contract,
    pytest.mark.skipif(not get_settings().wiremock_url, reason="WIREMOCK_URL is not configured"),
]


@pytest.fixture(autouse=True)
def clear_wiremock_journal() -> None:
    httpx.delete(f"{get_settings().wiremock_url}/__admin/requests", timeout=5)
    yield


def _client(timeout: float = 5.0) -> HttpPaymentClient:
    return HttpPaymentClient(get_settings().wiremock_url, timeout=timeout)


def _order() -> OrderRead:
    return OrderRead(
        id=42,
        user_id=7,
        amount=1499,
        currency="USD",
        status="created",
        created_at=datetime.now(UTC),
    )


@allure.feature("Payment contract")
@allure.story("Success")
@allure.title("A successful authorization returns the transaction id")
def test_authorize_success() -> None:
    result = run_async(_client().authorize(_order(), "success"))

    assert result.status == "authorized"
    assert result.transaction_id == "txn-success-001"

    journal = httpx.get(f"{get_settings().wiremock_url}/__admin/requests", timeout=5).json()
    request = journal["requests"][-1]["request"]
    assert request["headers"]["X-Scenario"] in ("success", ["success"])
    assert json.loads(request["body"]) == {
        "order_id": 42,
        "amount": 1499,
        "currency": "USD",
    }


@allure.feature("Payment contract")
@allure.story("Decline")
@allure.title("A declined authorization returns the decline reason")
def test_authorize_declined() -> None:
    result = run_async(_client().authorize(_order(), "declined"))

    assert result.status == "declined"
    assert result.transaction_id == "txn-declined-001"
    assert result.reason == "insufficient_funds"


@allure.feature("Payment contract")
@allure.story("Provider failure")
@allure.title("A 503 response is translated into PaymentProviderError")
def test_authorize_provider_error() -> None:
    with pytest.raises(PaymentProviderError, match="503"):
        run_async(_client().authorize(_order(), "error"))


@allure.feature("Payment contract")
@allure.story("Provider failure")
@allure.title("An unknown response is translated into PaymentProviderError")
def test_authorize_unknown_response() -> None:
    with pytest.raises(PaymentProviderError, match="404"):
        run_async(_client().authorize(_order(), "unknown"))  # type: ignore[arg-type]


@allure.feature("Payment contract")
@allure.story("Timeout")
@allure.title("A slow provider is cut off by the client timeout")
def test_authorize_timeout() -> None:
    with pytest.raises(PaymentProviderError, match="timed out"):
        run_async(_client(timeout=0.2).authorize(_order(), "timeout"))
