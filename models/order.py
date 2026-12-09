from datetime import datetime
from enum import StrEnum
from sqlite3 import Row
from typing import Any, Optional

from models.order_item import OrderItem
from utils.exceptions import InvalidOrderStatusError


class OrderStatus(StrEnum):
    """הסטטוסים האפשריים של הזמנה."""
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"

    def can_change_to(self, new_status: "OrderStatus") -> bool:
        """האם מותר לעבור מהסטטוס הנוכחי לסטטוס החדש."""
        return new_status in ALLOWED_TRANSITIONS[self]

    @property
    def is_active(self) -> bool:
        """הזמנה פעילה = שעוד לא הסתיימה (לא נמסרה ולא בוטלה)."""
        return self in (OrderStatus.PENDING, OrderStatus.CONFIRMED, OrderStatus.SHIPPED)


# מעברי הסטטוס המותרים - המקום היחיד במערכת שמגדיר את תהליך ההזמנה
ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}


class Order:
    """הזמנה של לקוח. מכילה רשימת פריטים (Composition) ומחשבת את הסכום הכולל."""

    def __init__(
        self,
        customer_id: int,
        status: OrderStatus | str = OrderStatus.PENDING,
        order_id: Optional[int] = None,
        created_at: Optional[str] = None,
        items: Optional[list[OrderItem]] = None,
    ) -> None:
        self._id = order_id
        self._customer_id = customer_id
        self._status = OrderStatus(status)
        self._created_at = created_at or datetime.now().isoformat(timespec="seconds")
        self._items: list[OrderItem] = []
        for item in items or []:
            self.add_item(item)

    # ---------- Properties ----------

    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def customer_id(self) -> int:
        return self._customer_id

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def created_at(self) -> str:
        return self._created_at

    @property
    def items(self) -> list[OrderItem]:
        """עותק של הרשימה - כדי שאי אפשר יהיה לשנות את הפריטים מבחוץ בלי add_item."""
        return list(self._items)

    @property
    def total_price(self) -> float:
        """הסכום הכולל - מחושב תמיד מהפריטים, אף פעם לא מתקבל מהמשתמש."""
        return round(sum(item.subtotal for item in self._items), 2)

    # ---------- פעולות ----------

    def add_item(self, new_item: OrderItem) -> None:
        """מוסיפה פריט. אם המוצר כבר בהזמנה - מאחדת את הכמויות (החלטה 13)."""
        existing = next(
            (item for item in self._items
             if new_item.product_id is not None and item.product_id == new_item.product_id),
            None,
        )
        if existing:
            existing.add_quantity(new_item.quantity)
        else:
            self._items.append(new_item)

    def change_status(self, new_status: OrderStatus | str) -> None:
        """משנה סטטוס רק אם המעבר הגיוני - אחרת זורקת InvalidOrderStatusError."""
        new_status = OrderStatus(new_status)
        if not self._status.can_change_to(new_status):
            raise InvalidOrderStatusError(self._status.value, new_status.value)
        self._status = new_status

    # ---------- המרות ----------

    @classmethod
    def from_row(cls, row: Row, items: list[OrderItem]) -> "Order":
        return cls(
            order_id=row["id"],
            customer_id=row["customer_id"],
            status=row["status"],
            created_at=row["created_at"],
            items=items,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "customer_id": self._customer_id,
            "status": self._status.value,
            "created_at": self._created_at,
            "total_price": self.total_price,
            "items": [item.to_dict() for item in self._items],
        }

    # ---------- Magic Methods ----------

    def __len__(self) -> int:
        """len(order) = מספר השורות בהזמנה."""
        return len(self._items)

    def __str__(self) -> str:
        return f"Order #{self._id} ({self._status.value}) - {len(self)} item(s), total {self.total_price:.2f}"

    def __repr__(self) -> str:
        return f"Order(id={self._id}, customer_id={self._customer_id}, status={self._status.value})"