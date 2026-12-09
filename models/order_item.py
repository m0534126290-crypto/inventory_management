from sqlite3 import Row
from typing import Any, Optional

from utils.validators import validate_non_negative, validate_not_empty, validate_positive_int


class OrderItem:
    """
    מוצר בודד בתוך הזמנה.
    שומר "תמונת מצב" של המוצר ברגע ההזמנה: שם ומחיר.
    """

    def __init__(
        self,
        product_id: Optional[int],
        product_name: str,
        quantity: int,
        unit_price: float,
        item_id: Optional[int] = None,
        order_id: Optional[int] = None,
    ) -> None:
        self._id = item_id
        self._order_id = order_id
        self._product_id = product_id  # None אם המוצר נמחק מאז
        self._product_name = validate_not_empty(product_name, "product_name")
        self._quantity = validate_positive_int(quantity, "quantity")
        self._unit_price = round(validate_non_negative(unit_price, "unit_price"), 2)

    # ---------- Properties ----------

    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def order_id(self) -> Optional[int]:
        return self._order_id

    @property
    def product_id(self) -> Optional[int]:
        return self._product_id

    @property
    def product_name(self) -> str:
        return self._product_name

    @property
    def quantity(self) -> int:
        return self._quantity

    @property
    def unit_price(self) -> float:
        return self._unit_price

    @property
    def subtotal(self) -> float:
        """מחיר כולל לשורה: כמות × מחיר יחידה."""
        return round(self._quantity * self._unit_price, 2)

    # ---------- פעולות ----------

    def add_quantity(self, extra: int) -> None:
        """מוסיפה כמות לשורה קיימת (כשאותו מוצר מופיע פעמיים - החלטה 13)."""
        self._quantity += validate_positive_int(extra, "quantity")

    # ---------- המרות ----------

    @classmethod
    def from_row(cls, row: Row) -> "OrderItem":
        return cls(
            item_id=row["id"],
            order_id=row["order_id"],
            product_id=row["product_id"],
            product_name=row["product_name"],
            quantity=row["quantity"],
            unit_price=row["unit_price"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "order_id": self._order_id,
            "product_id": self._product_id,
            "product_name": self._product_name,
            "quantity": self._quantity,
            "unit_price": self._unit_price,
            "subtotal": self.subtotal,
        }

    # ---------- Magic Methods ----------

    def __str__(self) -> str:
        return f"{self._product_name} × {self._quantity} @ {self._unit_price:.2f} = {self.subtotal:.2f}"

    def __repr__(self) -> str:
        return f"OrderItem(product_id={self._product_id}, quantity={self._quantity}, unit_price={self._unit_price})"