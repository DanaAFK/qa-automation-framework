import pytest

from framework.data_factory import order_payload, user_payload

pytestmark = pytest.mark.unit


def test_user_payloads_are_unique() -> None:
    payloads = [user_payload() for _ in range(1000)]

    assert len({payload["username"] for payload in payloads}) == 1000
    assert len({payload["email"] for payload in payloads}) == 1000


def test_order_payload_defaults_and_overrides() -> None:
    payload = order_payload(7)
    overridden = order_payload(7, amount=500, currency="EUR")

    assert payload == {"user_id": 7, "amount": 1499, "currency": "USD"}
    assert overridden == {"user_id": 7, "amount": 500, "currency": "EUR"}
