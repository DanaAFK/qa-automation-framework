from fastapi import APIRouter, HTTPException, Response, status

from app.dependencies import (
    EventPublisherDep,
    OrderRepositoryDep,
    PaymentClientDep,
    UserRepositoryDep,
)
from app.events import OrderCreatedEvent
from app.payments import PaymentProviderError
from app.schemas import OrderCreate, OrderPayRequest, OrderRead

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=list[OrderRead], summary="List orders")
def list_orders(repo: OrderRepositoryDep) -> list[OrderRead]:
    return repo.list()


@router.post(
    "",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an order and publish order.created",
)
async def create_order(
    payload: OrderCreate,
    response: Response,
    users: UserRepositoryDep,
    orders: OrderRepositoryDep,
    publisher: EventPublisherDep,
) -> OrderRead:
    if users.get(payload.user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    order = orders.create(payload)
    event = OrderCreatedEvent(
        order_id=order.id,
        user_id=order.user_id,
        amount=order.amount,
        currency=order.currency,
    )
    await publisher.publish(event)

    response.headers["Location"] = f"/api/v1/orders/{order.id}"
    return order


@router.get("/{order_id}", response_model=OrderRead, summary="Get an order by id")
def get_order(order_id: int, repo: OrderRepositoryDep) -> OrderRead:
    order = repo.get(order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.post(
    "/{order_id}/pay",
    response_model=OrderRead,
    summary="Authorize payment for an order",
)
async def pay_order(
    order_id: int,
    payload: OrderPayRequest,
    orders: OrderRepositoryDep,
    payments: PaymentClientDep,
) -> OrderRead:
    order = orders.get(order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.payment_status == "paid":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Order is already paid",
        )

    try:
        result = await payments.authorize(order, payload.scenario)
    except PaymentProviderError as exc:
        orders.mark_payment(order_id, "failed", None)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment provider is unavailable",
        ) from exc

    payment_status = "paid" if result.status == "authorized" else "declined"
    return orders.mark_payment(order_id, payment_status, result.transaction_id)
