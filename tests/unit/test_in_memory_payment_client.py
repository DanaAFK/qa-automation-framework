import asyncio
from datetime import UTC, datetime

import pytest

from app.payments import InMemoryPaymentClient, PaymentProviderError
from app.schemas import OrderRead

pytestmark = pytest.mark.unit


def _order() -> OrderRead:
    return OrderRead(
        id=1,
        user_id=2,
        amount=1499,
        currency="USD",
        status="created",
        created_at=datetime.now(UTC),
    )


def test_authorize_success() -> None:
    client = InMemoryPaymentClient()

    result = asyncio.run(client.authorize(_order(), "success"))

    assert result.status == "authorized"
    assert client.calls == [(1, "success")]


def test_authorize_declined() -> None:
    result = asyncio.run(InMemoryPaymentClient().authorize(_order(), "declined"))

    assert result.status == "declined"
    assert result.reason == "insufficient_funds"


@pytest.mark.parametrize("scenario", ["error", "timeout"])
def test_authorize_failures(scenario: str) -> None:
    with pytest.raises(PaymentProviderError):
        asyncio.run(InMemoryPaymentClient().authorize(_order(), scenario))


def test_reset_clears_calls() -> None:
    client = InMemoryPaymentClient()
    asyncio.run(client.authorize(_order(), "success"))

    client.reset()

    assert client.calls == []
