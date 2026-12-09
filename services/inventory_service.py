from typing import Any, Optional

from database import queries
from database.connection import db_transaction
from models.inventory_transaction import InventoryTransaction, TransactionType
from models.product import Product
from schemas.inventory_schema import StockStatus
from utils.exceptions import InsufficientStockError, ProductNotFoundError
from utils.logger import get_logger, log_execution_time

logger = get_logger("inventory")


class InventoryManager:
    """ניהול המלאי ותנועות המלאי."""

    # ---------- פונקציות עזר ----------

    @staticmethod
    def _get_product_or_raise(conn, product_id: int) -> Product:
        row = queries.select_product_by_id(conn, product_id)
        if row is None:
            raise ProductNotFoundError(product_id)
        return Product.from_row(row)

    @staticmethod
    def get_stock_status(product: Product) -> StockStatus:
        """קובעת את מצב המלאי של מוצר. 'אזל' קודם ל'נמוך' - כי הוא חמור יותר."""
        if product.is_out_of_stock:
            return StockStatus.OUT_OF_STOCK
        if product.is_low_stock:
            return StockStatus.LOW_STOCK
        return StockStatus.IN_STOCK

    @staticmethod
    def record_movement(
        conn,
        product: Product,
        transaction_type: TransactionType,
        quantity: int,
        description: str,
    ) -> None:
        """
        הפעולה המרכזית של המלאי: משנה את הכמות וגם רושמת את התנועה בהיסטוריה.
        לא פותחת Transaction בעצמה - מקבלת conn ממי שקרא לה.
        כך גם יצירת מוצר וגם יצירת הזמנה יכולות להשתמש בה בתוך ה-Transaction שלהן.
        """
        transaction = InventoryTransaction(
            product_id=product.id,
            transaction_type=transaction_type,
            quantity=quantity,
            description=description,
        )

        if not transaction_type.is_incoming and quantity > product.quantity:
            raise InsufficientStockError(product.name, quantity, product.quantity)

        queries.change_product_quantity(conn, product.id, transaction.signed_quantity)
        queries.insert_inventory_transaction(conn, transaction.to_dict())

        logger.info(
            f"Stock movement: product={product.id} ('{product.name}'), "
            f"{transaction_type.value} {transaction.signed_quantity:+d}, reason='{description}'"
        )

    # ---------- הוספה והפחתה ידנית ----------

    def add_stock(self, product_id: int, quantity: int, description: str) -> Product:
        with db_transaction() as conn:
            product = self._get_product_or_raise(conn, product_id)
            self.record_movement(conn, product, TransactionType.STOCK_IN, quantity, description)
            return self._get_product_or_raise(conn, product_id)

    def remove_stock(self, product_id: int, quantity: int, description: str) -> Product:
        with db_transaction() as conn:
            product = self._get_product_or_raise(conn, product_id)
            self.record_movement(conn, product, TransactionType.STOCK_OUT, quantity, description)
            return self._get_product_or_raise(conn, product_id)

    # ---------- תצוגה ----------

    @log_execution_time
    def get_inventory(self, status: Optional[StockStatus] = None) -> list[tuple[Product, StockStatus]]:
        """מצב המלאי של כל המוצרים, ואם נשלח status - רק המוצרים במצב הזה."""
        with db_transaction() as conn:
            rows = queries.select_all_products(conn)

        items = [(product, self.get_stock_status(product)) for product in map(Product.from_row, rows)]

        if status is not None:
            items = [item for item in items if item[1] == status]
        return items

    @log_execution_time
    def get_transactions(
        self,
        product_id: Optional[int] = None,
        transaction_type: Optional[TransactionType] = None,
    ) -> list[dict[str, Any]]:
        """היסטוריית התנועות, מהחדשה לישנה, עם סינון אופציונלי."""
        with db_transaction() as conn:
            if product_id is not None:
                self._get_product_or_raise(conn, product_id)  # 404 אם המוצר לא קיים

            history: list[dict[str, Any]] = []
            for row in queries.iter_transactions(
                conn,
                product_id=product_id,
                transaction_type=transaction_type.value if transaction_type else None,
            ):
                transaction = InventoryTransaction.from_row(row)
                history.append({**transaction.to_dict(), "product_name": row["product_name"]})

        return history