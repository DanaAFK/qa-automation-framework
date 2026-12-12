from typing import Any
from uuid import uuid4

from faker import Faker

fake = Faker()


def user_payload(**overrides: Any) -> dict[str, Any]:
    """Build a unique, valid user payload.

    Uniqueness matters as soon as tests run against a real PostgreSQL instance:
    the data survives between runs and unique constraints must not collide.
    """

    suffix = uuid4().hex[:10]
    payload: dict[str, Any] = {
        "name": fake.name(),
        "username": f"user_{suffix}",
        "email": f"user_{suffix}@example.com",
    }
    payload.update(overrides)
    return payload


def order_payload(user_id: int, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "user_id": user_id,
        "amount": 1499,
        "currency": "USD",
    }
    payload.update(overrides)
    return payload
