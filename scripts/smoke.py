"""End-to-end smoke for the Docker Compose stack."""

import json
import urllib.request
from uuid import uuid4

BASE_URL = "http://localhost:8000"


def call(method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        body = response.read()
        return response.status, json.loads(body) if body else {}


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


suffix = uuid4().hex[:10]

status, user = call(
    "POST",
    "/api/v1/users",
    {
        "name": "Smoke User",
        "username": f"smoke_{suffix}",
        "email": f"smoke_{suffix}@example.com",
    },
)
expect(status == 201, f"User creation failed: {status} {user}")

status, order = call(
    "POST",
    "/api/v1/orders",
    {"user_id": user["id"], "amount": 1499, "currency": "USD"},
)
expect(status == 201, f"Order creation failed: {status} {order}")

status, paid = call("POST", f"/api/v1/orders/{order['id']}/pay", {"scenario": "success"})
expect(status == 200, f"Payment failed: {status} {paid}")
expect(paid["payment_status"] == "paid", f"Unexpected payment status: {paid}")

status, declined_order = call(
    "POST",
    "/api/v1/orders",
    {"user_id": user["id"], "amount": 2599, "currency": "USD"},
)
expect(status == 201, f"Second order failed: {status} {declined_order}")

status, declined = call(
    "POST",
    f"/api/v1/orders/{declined_order['id']}/pay",
    {"scenario": "declined"},
)
expect(status == 200, f"Declined payment failed: {status} {declined}")
expect(declined["payment_status"] == "declined", f"Unexpected decline: {declined}")

print(f"Smoke OK: paid={paid['transaction_id']} declined={declined['transaction_id']}")
