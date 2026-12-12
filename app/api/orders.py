from fastapi import APIRouter, HTTPException, Response, status

from app.dependencies import EventPublisherDep, OrderRepositoryDep, UserRepositoryDep
from app.events import OrderCreatedEvent
from app.schemas import OrderCreate, OrderRead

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
