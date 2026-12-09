from datetime import datetime
from sqlite3 import Row
from typing import Any, Optional

from utils.validators import validate_email, validate_not_empty, validate_phone


class Customer:
    """מייצגת לקוח של החנות ושומרת על תקינות הנתונים שלו."""

    def __init__(
        self,
        full_name: str,
        email: str,
        phone: str,
        customer_id: Optional[int] = None,
        created_at: Optional[str] = None,
    ) -> None:
        self._id = customer_id
        # ההשמות עוברות דרך ה-setters, ולכן נבדקות
        self.full_name = full_name
        self.email = email
        self.phone = phone
        self._created_at = created_at or datetime.now().isoformat(timespec="seconds")

    # ---------- Properties ----------

    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def created_at(self) -> str:
        return self._created_at

    @property
    def full_name(self) -> str:
        return self._full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        self._full_name = validate_not_empty(value, "full_name")

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._email = validate_email(value)  # Regex + המרה לאותיות קטנות

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = validate_phone(value)  # Regex של טלפון ישראלי

    # ---------- המרות ----------

    @classmethod
    def from_row(cls, row: Row) -> "Customer":
        """יוצרת Customer משורה שנשלפה ממסד הנתונים."""
        return cls(
            customer_id=row["id"],
            full_name=row["full_name"],
            email=row["email"],
            phone=row["phone"],
            created_at=row["created_at"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "full_name": self._full_name,
            "email": self._email,
            "phone": self._phone,
            "created_at": self._created_at,
        }

    # ---------- Magic Methods ----------

    def __str__(self) -> str:
        return f"{self._full_name} <{self._email}>"

    def __repr__(self) -> str:
        return f"Customer(id={self._id}, full_name='{self._full_name}', email='{self._email}')"