from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class OrderCreatedEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: Literal["order.created"] = "order.created"
    order_id: int
    user_id: int
    amount: int
    currency: str
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
