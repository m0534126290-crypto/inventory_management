from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from models.order import OrderStatus


# ---------- בקשות (מה שנשלח לשרת) ----------

class OrderItemCreate(BaseModel):
    """פריט אחד בהזמנה חדשה - רק מוצר וכמות. המחיר נלקח מהמערכת."""
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)

    model_config = ConfigDict(extra="forbid")


class OrderCreate(BaseModel):
    """יצירת הזמנה: לקוח + לפחות פריט אחד."""
    customer_id: int = Field(..., gt=0)
    items: list[OrderItemCreate] = Field(..., min_length=1)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "customer_id": 1,
                "items": [
                    {"product_id": 1, "quantity": 2},
                    {"product_id": 3, "quantity": 1},
                ],
            }
        },
    )


class OrderStatusUpdate(BaseModel):
    """עדכון סטטוס הזמנה."""
    status: OrderStatus

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"status": "CONFIRMED"}},
    )


# ---------- תשובות (מה שהשרת מחזיר) ----------

class OrderItemResponse(BaseModel):
    product_id: Optional[int]
    product_name: str
    quantity: int
    unit_price: float
    subtotal: float


class OrderResponse(BaseModel):
    id: int
    customer_id: int
    status: OrderStatus
    created_at: str
    total_price: float
    items: list[OrderItemResponse]