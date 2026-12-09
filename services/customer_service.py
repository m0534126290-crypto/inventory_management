from typing import Optional

from database import queries
from database.connection import db_transaction
from models.customer import Customer
from schemas.customer_schema import CustomerCreate, CustomerUpdate
from utils.exceptions import (
    ConflictError,
    CustomerNotFoundError,
    DuplicateEmailError,
    InvalidDataError,
)
from utils.logger import get_logger, log_execution_time

logger = get_logger("customers")


class CustomerService:
    """הלוגיקה העסקית של ניהול לקוחות."""

    # ---------- פונקציות עזר פנימיות ----------

    @staticmethod
    def _get_or_raise(conn, customer_id: int) -> Customer:
        """שולפת לקוח לפי ID, או זורקת CustomerNotFoundError אם לא קיים."""
        row = queries.select_customer_by_id(conn, customer_id)
        if row is None:
            raise CustomerNotFoundError(customer_id)
        return Customer.from_row(row)

    @staticmethod
    def _ensure_email_is_unique(conn, email: str, exclude_id: Optional[int] = None) -> None:
        if queries.select_customer_by_email(conn, email, exclude_id) is not None:
            raise DuplicateEmailError(email)

    # ---------- שליפה ----------

    @log_execution_time
    def get_customers(self, name: Optional[str] = None) -> list[Customer]:
        """כל הלקוחות, או - אם נשלח שם - רק הלקוחות שהשם שלהם מתאים לחיפוש."""
        search_term = name.strip() if name else ""

        with db_transaction() as conn:
            if search_term:
                rows = queries.search_customers_by_name(conn, search_term)
            else:
                rows = queries.select_all_customers(conn)

        return [Customer.from_row(row) for row in rows]

    def get_customer(self, customer_id: int) -> Customer:
        with db_transaction() as conn:
            return self._get_or_raise(conn, customer_id)

    # ---------- יצירה, עדכון ומחיקה ----------

    def create_customer(self, data: CustomerCreate) -> Customer:
        customer = Customer(**data.model_dump())  # בדיקת מייל וטלפון ב-setters

        with db_transaction() as conn:
            self._ensure_email_is_unique(conn, customer.email)
            new_id = queries.insert_customer(conn, customer.to_dict())
            created = self._get_or_raise(conn, new_id)

        logger.info(f"Customer created: id={created.id}, name='{created.full_name}'")
        return created

    def update_customer(self, customer_id: int, data: CustomerUpdate) -> Customer:
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            raise InvalidDataError("No fields to update were provided")

        with db_transaction() as conn:
            customer = self._get_or_raise(conn, customer_id)

            for field, value in changes.items():
                setattr(customer, field, value)  # עובר דרך ה-setter - כלומר נבדק

            if "email" in changes:
                self._ensure_email_is_unique(conn, customer.email, exclude_id=customer_id)

            queries.update_customer(conn, customer_id, customer.to_dict())

        logger.info(f"Customer updated: id={customer_id}, changed fields={list(changes)}")
        return customer

    def delete_customer(self, customer_id: int) -> None:
        with db_transaction() as conn:
            customer = self._get_or_raise(conn, customer_id)

            orders_count = queries.count_orders_for_customer(conn, customer_id)
            if orders_count > 0:
                raise ConflictError(
                    f"Cannot delete '{customer.full_name}': "
                    f"the customer has {orders_count} order(s) in the history"
                )

            queries.delete_customer(conn, customer_id)

        logger.info(f"Customer deleted: id={customer_id}, name='{customer.full_name}'")