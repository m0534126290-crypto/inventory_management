from datetime import date
from typing import Optional

from fastapi import APIRouter, Query, status

from models.order import Order, OrderStatus
from schemas.order_schema import OrderCreate, OrderResponse, OrderStatusUpdate
from services.order_service import OrderManager

router = APIRouter(prefix="/orders", tags=["Orders"])
order_manager = OrderManager()


def to_order_response(order: Order) -> OrderResponse:
    """ממירה אובייקט Order פנימי למודל התגובה."""
    return OrderResponse(**order.to_dict())


@router.get("", response_model=list[OrderResponse])
def get_orders(
    order_status: Optional[OrderStatus] = Query(None, alias="status"),
    customer_id: Optional[int] = Query(None, gt=0),
    date_from: Optional[date] = Query(None, description="YYYY-MM-DD"),
    date_to: Optional[date] = Query(None, description="YYYY-MM-DD"),
) -> list[OrderResponse]:
    """כל ההזמנות, עם סינון אופציונלי לפי סטטוס, לקוח וטווח תאריכים."""
    orders = order_manager.get_orders(
        customer_id=customer_id,
        status=order_status,
        date_from=date_from,
        date_to=date_to,
    )
    return [to_order_response(o) for o in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int) -> OrderResponse:
    """הצגת הזמנה לפי ID, כולל הפריטים והסכום הכולל."""
    return to_order_response(order_manager.get_order(order_id))


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(data: OrderCreate) -> OrderResponse:
    """יצירת הזמנה חדשה - מוריד מלאי ומחשב סכום בשרת."""
    return to_order_response(order_manager.create_order(data))


@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(order_id: int, data: OrderStatusUpdate) -> OrderResponse:
    """עדכון סטטוס - רק מעברים הגיוניים. CANCELLED = ביטול מלא."""
    return to_order_response(order_manager.update_status(order_id, data.status))


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(order_id: int) -> OrderResponse:
    """ביטול הזמנה והחזרת הכמויות למלאי."""
    return to_order_response(order_manager.cancel_order(order_id))