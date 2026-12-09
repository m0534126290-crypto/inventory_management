from datetime import date
from sqlite3 import Row
from typing import Optional

from database import queries
from database.connection import db_transaction
from models.inventory_transaction import TransactionType
from models.order import Order, OrderStatus
from models.order_item import OrderItem
from models.product import Product
from schemas.order_schema import OrderCreate
from services.inventory_service import InventoryManager
from utils.exceptions import (
    CustomerNotFoundError,
    InvalidDataError,
    OrderNotFoundError,
    ProductNotFoundError,
)
from utils.logger import get_logger, log_execution_time

logger = get_logger("orders")


class OrderManager:
    """ניהול תהליך יצירת ההזמנות ועדכונן."""

    # ---------- פונקציות עזר ----------

    @staticmethod
    def _get_product(conn, product_id: int) -> Product:
        row = queries.select_product_by_id(conn, product_id)
        if row is None:
            raise ProductNotFoundError(product_id)
        return Product.from_row(row)

    @staticmethod
    def _ensure_customer_exists(conn, customer_id: int) -> None:
        if queries.select_customer_by_id(conn, customer_id) is None:
            raise CustomerNotFoundError(customer_id)

    @staticmethod
    def _build_order(conn, row: Row) -> Order:
        """בונה אובייקט Order משורת הזמנה + הפריטים שלה."""
        items = [OrderItem.from_row(item_row) for item_row in queries.select_order_items(conn, row["id"])]
        return Order.from_row(row, items)

    def _load_order(self, conn, order_id: int) -> Order:
        row = queries.select_order_by_id(conn, order_id)
        if row is None:
            raise OrderNotFoundError(order_id)
        return self._build_order(conn, row)

    # ---------- יצירת הזמנה ----------

    def create_order(self, data: OrderCreate) -> Order:
        """
        יצירת הזמנה - הכל ב-Transaction אחת:
        אם משהו נכשל באמצע (למשל אין מלאי למוצר השלישי) - שום דבר לא נשמר.
        """
        with db_transaction() as conn:
            # 1. הלקוח חייב להיות קיים
            self._ensure_customer_exists(conn, data.customer_id)

            # 2. בונים את ההזמנה בזיכרון - עם שם ומחיר נוכחיים של כל מוצר
            order = Order(customer_id=data.customer_id)
            products: dict[int, Product] = {}

            for requested in data.items:
                if requested.product_id not in products:
                    products[requested.product_id] = self._get_product(conn, requested.product_id)
                product = products[requested.product_id]

                order.add_item(OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    quantity=requested.quantity,
                    unit_price=product.price,
                ))

            # 3. שומרים את ההזמנה - הסכום מחושב ע"י Order.total_price
            order_id = queries.insert_order(conn, {
                "customer_id": order.customer_id,
                "total_price": order.total_price,
                "status": order.status.value,
                "created_at": order.created_at,
            })

            # 4. שומרים כל פריט ומורידים מלאי (record_movement בודקת שיש מספיק)
            for item in order.items:
                queries.insert_order_item(conn, order_id, item.to_dict())
                InventoryManager.record_movement(
                    conn,
                    products[item.product_id],
                    TransactionType.ORDER,
                    item.quantity,
                    f"Order #{order_id}",
                )

            created = self._load_order(conn, order_id)

        logger.info(
            f"Order created: id={created.id}, customer={created.customer_id}, "
            f"items={len(created)}, total={created.total_price}"
        )
        return created

    # ---------- שליפה ----------

    def get_order(self, order_id: int) -> Order:
        with db_transaction() as conn:
            return self._load_order(conn, order_id)

    @log_execution_time
    def get_orders(
        self,
        customer_id: Optional[int] = None,
        status: Optional[OrderStatus] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
    ) -> list[Order]:
        """כל ההזמנות, עם סינון אופציונלי לפי לקוח, סטטוס וטווח תאריכים."""
        if date_from and date_to and date_from > date_to:
            raise InvalidDataError("date_from cannot be after date_to")

        with db_transaction() as conn:
            if customer_id is not None:
                self._ensure_customer_exists(conn, customer_id)

            rows = queries.search_orders(
                conn,
                customer_id=customer_id,
                status=status.value if status else None,
                date_from=date_from.isoformat() if date_from else None,
                date_to=date_to.isoformat() if date_to else None,
            )
            return [self._build_order(conn, row) for row in rows]

    # ---------- עדכון סטטוס וביטול ----------

    def update_status(self, order_id: int, new_status: OrderStatus) -> Order:
        # החלטה 12: CANCELLED דרך עדכון סטטוס = ביטול מלא, כולל החזרת מלאי
        if new_status == OrderStatus.CANCELLED:
            return self.cancel_order(order_id)

        with db_transaction() as conn:
            order = self._load_order(conn, order_id)
            old_status = order.status
            order.change_status(new_status)  # זורקת InvalidOrderStatusError אם המעבר לא הגיוני
            queries.update_order_status(conn, order_id, order.status.value)

        logger.info(f"Order {order_id} status: {old_status.value} -> {order.status.value}")
        return order

    def cancel_order(self, order_id: int) -> Order:
        """ביטול הזמנה והחזרת כל הכמויות למלאי."""
        with db_transaction() as conn:
            order = self._load_order(conn, order_id)
            order.change_status(OrderStatus.CANCELLED)  # נכשל אם ההזמנה נשלחה / נמסרה / כבר בוטלה

            for item in order.items:
                product = self._get_product(conn, item.product_id)
                InventoryManager.record_movement(
                    conn,
                    product,
                    TransactionType.CANCEL_ORDER,
                    item.quantity,
                    f"Cancel order #{order_id}",
                )

            queries.update_order_status(conn, order_id, order.status.value)

        logger.info(f"Order {order_id} cancelled - stock returned for {len(order)} item(s)")
        return order