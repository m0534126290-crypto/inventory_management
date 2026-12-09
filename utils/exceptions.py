class AppError(Exception):
    """חריגת בסיס לכל השגיאות של המערכת. כל חריגה יודעת איזה קוד HTTP להחזיר."""

    status_code: int = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


# ---------- 404 - לא נמצא ----------

class NotFoundError(AppError):
    status_code = 404


class ProductNotFoundError(NotFoundError):
    def __init__(self, product_id: int) -> None:
        super().__init__(f"Product with id {product_id} was not found")
        self.product_id = product_id


class CustomerNotFoundError(NotFoundError):
    def __init__(self, customer_id: int) -> None:
        super().__init__(f"Customer with id {customer_id} was not found")
        self.customer_id = customer_id


class OrderNotFoundError(NotFoundError):
    def __init__(self, order_id: int) -> None:
        super().__init__(f"Order with id {order_id} was not found")
        self.order_id = order_id


# ---------- 409 - התנגשות ----------

class ConflictError(AppError):
    """פעולה שמתנגשת במצב הקיים, למשל מייל כפול או מחיקה חסומה."""
    status_code = 409


class DuplicateEmailError(ConflictError):
    def __init__(self, email: str) -> None:
        super().__init__(f"A customer with email '{email}' already exists")


# ---------- 400 - בקשה לא תקינה ----------

class InsufficientStockError(AppError):
    def __init__(self, product_name: str, requested: int, available: int) -> None:
        super().__init__(
            f"Not enough stock for '{product_name}': "
            f"requested {requested}, available {available}"
        )


class InvalidOrderStatusError(AppError):
    def __init__(self, current: str, new: str) -> None:
        super().__init__(f"Cannot change order status from {current} to {new}")


class InvalidDataError(AppError):
    """נתונים שאינם תקינים, למשל מחיר שלילי או מייל במבנה שגוי."""