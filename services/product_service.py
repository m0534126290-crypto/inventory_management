from typing import Optional

from database import queries
from database.connection import db_transaction
from models.product import Product, ProductCategory
from schemas.product_schema import ProductCreate, ProductUpdate
from utils.exceptions import ConflictError, InvalidDataError, ProductNotFoundError
from utils.logger import get_logger, log_execution_time
from models.inventory_transaction import TransactionType
from services.inventory_service import InventoryManager

logger = get_logger("products")


class ProductService:
    """הלוגיקה העסקית של ניהול מוצרים."""

    # ---------- פונקציות עזר פנימיות ----------

    @staticmethod
    def _get_or_raise(conn, product_id: int) -> Product:
        """שולפת מוצר לפי ID, או זורקת ProductNotFoundError אם לא קיים."""
        row = queries.select_product_by_id(conn, product_id)
        if row is None:
            raise ProductNotFoundError(product_id)
        return Product.from_row(row)

    @staticmethod
    def _ensure_name_is_unique(conn, name: str, exclude_id: Optional[int] = None) -> None:
        if queries.select_product_by_name(conn, name, exclude_id) is not None:
            raise ConflictError(f"A product named '{name}' already exists")

    # ---------- שליפה ----------

    @log_execution_time
    def get_all_products(self) -> list[Product]:
        with db_transaction() as conn:
            rows = queries.select_all_products(conn)
        return [Product.from_row(row) for row in rows]

    def get_product(self, product_id: int) -> Product:
        with db_transaction() as conn:
            return self._get_or_raise(conn, product_id)

    @log_execution_time
    def search_products(
        self,
        name: Optional[str] = None,
        category: Optional[ProductCategory] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        sort_by: str = "id",
        descending: bool = False,
    ) -> list[Product]:
        if min_price is not None and max_price is not None and min_price > max_price:
            raise InvalidDataError("min_price cannot be greater than max_price")

        with db_transaction() as conn:
            rows = queries.search_products(
                conn,
                name=name,
                category=category.value if category else None,
                min_price=min_price,
                max_price=max_price,
                sort_by=sort_by,
                descending=descending,
            )
        return [Product.from_row(row) for row in rows]

    def get_low_stock_products(self) -> list[Product]:
        with db_transaction() as conn:
            rows = queries.select_low_stock_products(conn)
        return [Product.from_row(row) for row in rows]

    # ---------- יצירה, עדכון ומחיקה ----------

    def create_product(self, data: ProductCreate) -> Product:
        product = Product(**data.model_dump())  # עובר את כל הבדיקות של המחלקה
        initial_quantity = product.quantity

        with db_transaction() as conn:
            self._ensure_name_is_unique(conn, product.name)

            # המוצר נשמר עם כמות 0, והכמות ההתחלתית נכנסת כתנועת מלאי (החלטה 5)
            new_id = queries.insert_product(conn, {**product.to_dict(), "quantity": 0})
            created = self._get_or_raise(conn, new_id)

            if initial_quantity > 0:
                InventoryManager.record_movement(
                    conn, created, TransactionType.STOCK_IN, initial_quantity, "Initial stock"
                )
                created = self._get_or_raise(conn, new_id)

        logger.info(f"Product created: id={created.id}, name='{created.name}', quantity={created.quantity}")
        return created

    def update_product(self, product_id: int, data: ProductUpdate) -> Product:
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            raise InvalidDataError("No fields to update were provided")

        with db_transaction() as conn:
            product = self._get_or_raise(conn, product_id)

            for field, value in changes.items():
                setattr(product, field, value)  # עובר דרך ה-setter - כלומר נבדק

            if "name" in changes:
                self._ensure_name_is_unique(conn, product.name, exclude_id=product_id)

            queries.update_product(conn, product_id, product.to_dict())

        logger.info(f"Product updated: id={product_id}, changed fields={list(changes)}")
        return product

    def delete_product(self, product_id: int) -> None:
        with db_transaction() as conn:
            product = self._get_or_raise(conn, product_id)

            active_orders = queries.count_active_orders_for_product(conn, product_id)
            if active_orders > 0:
                raise ConflictError(
                    f"Cannot delete '{product.name}': it appears in {active_orders} active order(s)"
                )

            queries.delete_product(conn, product_id)

        logger.info(f"Product deleted: id={product_id}, name='{product.name}'")