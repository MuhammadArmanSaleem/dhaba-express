"""Place, list, read, cancel and watch orders. (Milestones 5 and 7)
"""

import asyncio
import time
from collections.abc import AsyncIterable
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from fastapi.sse import EventSourceResponse, ServerSentEvent
from sqlalchemy import update
from sqlmodel import Session, col, select

from app.config import get_settings
from app.database import SessionDep, engine
from app.errors import BadOrder, CannotCancel, OrderNotFound
from app.models import Dish, Order, OrderItem
from app.schemas import FINAL_STATUSES, OrderCreate, OrderPublic, OrderStatus, StatusEvent
from app.security import CurrentUser

router = APIRouter(prefix="/orders", tags=["orders"])


def get_owned_order(order_id: Annotated[int, Path(ge=1)], user: CurrentUser, session: SessionDep) -> Order:
    order = session.get(Order, order_id)
    if order is None or (order.user_id != user.id and user.role != "staff"):
        raise OrderNotFound()
    return order


OwnedOrder = Annotated[Order, Depends(get_owned_order)]


@router.post("", response_model=OrderPublic, status_code=201)
def place_order(data: OrderCreate, user: CurrentUser, session: SessionDep) -> OrderPublic:
    ids = [item.dish_id for item in data.items]
    dishes = {dish.id: dish for dish in session.exec(select(Dish).where(col(Dish.id).in_(ids))).all()}
    order = Order(user_id=user.id, address=data.address, note=data.note)
    for item in data.items:
        dish = dishes.get(item.dish_id)
        if dish is None:
            raise BadOrder(f"We do not sell dish {item.dish_id}")
        if not dish.available:
            raise BadOrder(f"{dish.name} is sold out today")
        order.items.append(OrderItem(dish_id=dish.id, dish_name=dish.name, quantity=item.quantity,
                                     unit_price=dish.price, line_total=dish.price * item.quantity))
    order.total = sum(item.line_total for item in order.items)
    session.add(order)
    session.commit()
    session.refresh(order)
    return OrderPublic.model_validate(order)


@router.get("", response_model=list[OrderPublic])
def list_orders(user: CurrentUser, session: SessionDep, status: OrderStatus | None = None,
                limit: Annotated[int, Query(ge=1, le=50)] = 20,
                offset: Annotated[int, Query(ge=0)] = 0) -> list[OrderPublic]:
    statement = select(Order).order_by(Order.id.desc()).offset(offset).limit(limit)
    if user.role != "staff":
        statement = statement.where(Order.user_id == user.id)
    if status is not None:
        statement = statement.where(Order.status == status)
    return session.exec(statement).all()


@router.get("/{order_id}", response_model=OrderPublic)
def read_order(order: OwnedOrder) -> OrderPublic:
    return order


@router.post("/{order_id}/cancel", response_model=OrderPublic)
def cancel_order(order: OwnedOrder, session: SessionDep) -> OrderPublic:
    result = session.execute(update(Order).where(Order.id == order.id, Order.status == "placed").values(status="cancelled"))
    session.commit()
    if result.rowcount != 1:
        raise CannotCancel()
    session.refresh(order)
    return order


def current_status(order_id: int) -> StatusEvent:
    with Session(engine) as session:
        order = session.get(Order, order_id)
        return StatusEvent(order_id=order.id, status=order.status, delivery_minutes=order.delivery_minutes)


@router.get("/{order_id}/events", response_class=EventSourceResponse)
async def order_events(order: OwnedOrder) -> AsyncIterable[ServerSentEvent]:
    settings = get_settings()
    deadline = time.monotonic() + settings.events_max_seconds
    last: StatusEvent | None = None
    while time.monotonic() < deadline:
        event = current_status(order.id)
        if last != event:
            yield ServerSentEvent(data=event, event="status")
            last = event
        if event.status in FINAL_STATUSES:
            return
        await asyncio.sleep(settings.poll_seconds)
