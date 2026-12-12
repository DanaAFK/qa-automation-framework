from typing import Protocol

import httpx
from pydantic import BaseModel

from app.schemas import OrderRead, PaymentScenario


class PaymentProviderError(Exception):
    """Raised when the payment provider is unavailable or returns an unknown error."""


class PaymentResult(BaseModel):
    transaction_id: str
    status: str
    reason: str | None = None


class PaymentClient(Protocol):
    async def authorize(
        self,
        order: OrderRead,
        scenario: PaymentScenario,
    ) -> PaymentResult: ...


class HttpPaymentClient:
    def __init__(self, base_url: str, timeout: float = 5.0) -> None:
        self._base_url = base_url
        self._timeout = timeout

    async def authorize(
        self,
        order: OrderRead,
        scenario: PaymentScenario,
    ) -> PaymentResult:
        payload = {
            "order_id": order.id,
            "amount": order.amount,
            "currency": order.currency,
        }
        try:
            async with httpx.AsyncClient(base_url=self._base_url, timeout=self._timeout) as client:
                response = await client.post(
                    "/payments/authorize",
                    json=payload,
                    headers={"X-Scenario": scenario},
                )
        except httpx.TimeoutException as exc:
            raise PaymentProviderError("Payment provider timed out") from exc

        if response.status_code in (200, 402):
            return PaymentResult.model_validate(response.json())
        raise PaymentProviderError(f"Payment provider returned {response.status_code}")


class InMemoryPaymentClient:
    """Deterministic payment provider for tests and local runs without WireMock."""

    def __init__(self) -> None:
        self.calls: list[tuple[int, PaymentScenario]] = []

    async def authorize(
        self,
        order: OrderRead,
        scenario: PaymentScenario,
    ) -> PaymentResult:
        self.calls.append((order.id, scenario))

        if scenario == "declined":
            return PaymentResult(
                transaction_id=f"txn-declined-{order.id}",
                status="declined",
                reason="insufficient_funds",
            )
        if scenario == "error":
            raise PaymentProviderError("Payment provider is unavailable")
        if scenario == "timeout":
            raise PaymentProviderError("Payment provider timed out")
        return PaymentResult(
            transaction_id=f"txn-success-{order.id}",
            status="authorized",
        )

    def reset(self) -> None:
        self.calls.clear()


in_memory_payment_client = InMemoryPaymentClient()
