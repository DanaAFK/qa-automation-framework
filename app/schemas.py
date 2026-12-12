from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class HealthResponse(BaseModel):
    status: str
    service: str
    environment: str


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr


class UserRead(UserCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class OrderCreate(BaseModel):
    user_id: int = Field(gt=0)
    amount: int = Field(gt=0, description="Amount in minor currency units")
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")


class OrderRead(OrderCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    payment_status: str = "pending"
    transaction_id: str | None = None
    created_at: datetime


PaymentScenario = Literal["success", "declined", "error", "timeout"]


class OrderPayRequest(BaseModel):
    scenario: PaymentScenario = "success"
