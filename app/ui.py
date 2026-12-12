from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.dependencies import (
    EventPublisherDep,
    OrderRepositoryDep,
    PaymentClientDep,
    UserRepositoryDep,
)
from app.events import OrderCreatedEvent
from app.payments import PaymentProviderError
from app.schemas import OrderCreate, PaymentScenario

router = APIRouter(tags=["ui"])
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


def _page(
    request: Request, orders: OrderRepositoryDep, users: UserRepositoryDep, error: str | None = None
):
    return templates.TemplateResponse(
        request,
        "orders.html",
        {
            "orders": orders.list(),
            "users": users.list(),
            "error": error,
        },
    )


@router.get("/ui", response_class=HTMLResponse)
def orders_page(
    request: Request,
    orders: OrderRepositoryDep,
    users: UserRepositoryDep,
):
    return _page(request, orders, users, request.query_params.get("error"))


@router.post("/ui/orders")
async def create_order_ui(
    request: Request,
    users: UserRepositoryDep,
    orders: OrderRepositoryDep,
    publisher: EventPublisherDep,
    user_id: Annotated[int, Form()],
    amount: Annotated[int, Form()],
):
    if users.get(user_id) is None:
        return _page(request, orders, users, "User not found")

    try:
        payload = OrderCreate(user_id=user_id, amount=amount, currency="USD")
    except ValidationError:
        return _page(request, orders, users, "Amount must be positive")

    order = orders.create(payload)
    await publisher.publish(
        OrderCreatedEvent(
            order_id=order.id,
            user_id=order.user_id,
            amount=order.amount,
            currency=order.currency,
        )
    )
    return RedirectResponse("/ui", status_code=303)


@router.post("/ui/orders/{order_id}/pay")
async def pay_order_ui(
    order_id: int,
    orders: OrderRepositoryDep,
    payments: PaymentClientDep,
    scenario: Annotated[PaymentScenario, Form()] = "success",
):
    order = orders.get(order_id)
    if order is None:
        return RedirectResponse("/ui?error=Order+not+found", status_code=303)
    if order.payment_status == "paid":
        return RedirectResponse("/ui?error=Order+is+already+paid", status_code=303)

    try:
        result = await payments.authorize(order, scenario)
    except PaymentProviderError:
        orders.mark_payment(order_id, "failed", None)
        return RedirectResponse("/ui?error=Payment+provider+is+unavailable", status_code=303)

    payment_status = "paid" if result.status == "authorized" else "declined"
    orders.mark_payment(order_id, payment_status, result.transaction_id)
    return RedirectResponse("/ui", status_code=303)
