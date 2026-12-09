from datetime import datetime
from enum import StrEnum
from sqlite3 import Row
from typing import Any, Optional

from utils.exceptions import InvalidDataError
from utils.validators import validate_non_negative, validate_not_empty


class ProductCategory(StrEnum):
    """הקטגוריות הקבועות של החנות."""
    KITCHEN = "Kitchen"
    CLEANING = "Cleaning"
    LIGHTING = "Lighting"
    CLIMATE = "Climate"
    ACCESSORIES = "Accessories"


class Product:
    """מייצגת מוצר בחנות ושומרת על תקינות הנתונים שלו."""

    def __init__(
        self,
        name: str,
        category: ProductCategory | str,
        price: float,
        quantity: int,
        minimum_stock: int = 0,
        description: str = "",
        product_id: Optional[int] = None,
        created_at: Optional[str] = None,
    ) -> None:
        self._id = product_id
        # ההשמות הבאות עוברות דרך ה-setters, ולכן נבדקות
        self.name = name
        self.description = description
        self.category = category
        self.price = price
        self.quantity = quantity
        self.minimum_stock = minimum_stock
        self._created_at = created_at or datetime.now().isoformat(timespec="seconds")

    # ---------- Properties ----------

    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def created_at(self) -> str:
        return self._created_at

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = validate_not_empty(value, "name")

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: Optional[str]) -> None:
        self._description = (value or "").strip()

    @property
    def category(self) -> ProductCategory:
        return self._category

    @category.setter
    def category(self, value: ProductCategory | str) -> None:
        try:
            self._category = ProductCategory(value)
        except ValueError:
            allowed = ", ".join(c.value for c in ProductCategory)
            raise InvalidDataError(f"Invalid category '{value}'. Allowed: {allowed}")

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        self._price = round(validate_non_negative(value, "price"), 2)

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        self._quantity = validate_non_negative(value, "quantity")

    @property
    def minimum_stock(self) -> int:
        return self._minimum_stock

    @minimum_stock.setter
    def minimum_stock(self, value: int) -> None:
        self._minimum_stock = validate_non_negative(value, "minimum_stock")

    # ---------- מצב המלאי ----------

    @property
    def is_low_stock(self) -> bool:
        """האם הכמות במלאי מתחת לכמות המינימלית."""
        return self._quantity < self._minimum_stock

    @property
    def is_out_of_stock(self) -> bool:
        return self._quantity == 0

    # ---------- המרות ----------

    @classmethod
    def from_row(cls, row: Row) -> "Product":
        """יוצרת Product משורה שנשלפה ממסד הנתונים."""
        return cls(
            product_id=row["id"],
            name=row["name"],
            description=row["description"],
            category=row["category"],
            price=row["price"],
            quantity=row["quantity"],
            minimum_stock=row["minimum_stock"],
            created_at=row["created_at"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "name": self._name,
            "description": self._description,
            "category": self._category.value,
            "price": self._price,
            "quantity": self._quantity,
            "minimum_stock": self._minimum_stock,
            "created_at": self._created_at,
            "is_low_stock": self.is_low_stock,
        }

    # ---------- Magic Methods ----------

    def __str__(self) -> str:
        return f"{self._name} ({self._category.value}) - {self._price:.2f} ILS, stock: {self._quantity}"

    def __repr__(self) -> str:
        return f"Product(id={self._id}, name='{self._name}', price={self._price}, quantity={self._quantity})"