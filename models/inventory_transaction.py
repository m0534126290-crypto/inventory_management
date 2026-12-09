from datetime import datetime
from enum import StrEnum
from sqlite3 import Row
from typing import Any, Optional

from utils.validators import validate_not_empty, validate_positive_int


class TransactionType(StrEnum):
    """סוגי תנועות המלאי."""
    STOCK_IN = "STOCK_IN"          # הוספת מלאי ידנית
    STOCK_OUT = "STOCK_OUT"        # הפחתת מלאי ידנית
    ORDER = "ORDER"                # הפחתה בעקבות הזמנה
    CANCEL_ORDER = "CANCEL_ORDER"  # החזרה בעקבות ביטול הזמנה

    @property
    def is_incoming(self) -> bool:
        """האם התנועה מוסיפה למלאי."""
        return self in (TransactionType.STOCK_IN, TransactionType.CANCEL_ORDER)

    @property
    def sign(self) -> int:
        """+1 לתנועה שמוסיפה, -1 לתנועה שמורידה."""
        return 1 if self.is_incoming else -1


class InventoryTransaction:
    """
    רשומה אחת בהיסטוריית המלאי.
    תנועה היא רישום היסטורי - אחרי שנוצרה, אי אפשר לשנות אותה.
    """

    def __init__(
        self,
        product_id: int,
        transaction_type: TransactionType | str,
        quantity: int,
        description: str,
        transaction_id: Optional[int] = None,
        created_at: Optional[str] = None,
    ) -> None:
        self._id = transaction_id
        self._product_id = product_id
        self._transaction_type = TransactionType(transaction_type)
        self._quantity = validate_positive_int(quantity, "quantity")
        self._description = validate_not_empty(description, "description")
        self._created_at = created_at or datetime.now().isoformat(timespec="seconds")

    # ---------- Properties (קריאה בלבד) ----------

    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def product_id(self) -> int:
        return self._product_id

    @property
    def transaction_type(self) -> TransactionType:
        return self._transaction_type

    @property
    def quantity(self) -> int:
        return self._quantity

    @property
    def description(self) -> str:
        return self._description

    @property
    def created_at(self) -> str:
        return self._created_at

    @property
    def signed_quantity(self) -> int:
        """הכמות עם סימן: חיובית אם נוספה למלאי, שלילית אם הורדה."""
        return self._quantity * self._transaction_type.sign

    # ---------- המרות ----------

    @classmethod
    def from_row(cls, row: Row) -> "InventoryTransaction":
        return cls(
            transaction_id=row["id"],
            product_id=row["product_id"],
            transaction_type=row["transaction_type"],
            quantity=row["quantity"],
            description=row["description"],
            created_at=row["created_at"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "product_id": self._product_id,
            "transaction_type": self._transaction_type.value,
            "quantity": self._quantity,
            "signed_quantity": self.signed_quantity,
            "description": self._description,
            "created_at": self._created_at,
        }

    # ---------- Magic Methods ----------

    def __str__(self) -> str:
        return (
            f"[{self._created_at}] {self._transaction_type.value} "
            f"{self.signed_quantity:+d} (product {self._product_id}): {self._description}"
        )

    def __repr__(self) -> str:
        return (
            f"InventoryTransaction(id={self._id}, product_id={self._product_id}, "
            f"type={self._transaction_type.value}, quantity={self._quantity})"
        )