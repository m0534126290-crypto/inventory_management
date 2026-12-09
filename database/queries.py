import sqlite3
from typing import Any, Optional

# ============================================================
#                         PRODUCTS
# ============================================================

# עמודות שמותר למיין לפיהן (רשימה לבנה - ראו הסבר)
PRODUCT_SORT_COLUMNS: dict[str, str] = {
    "id": "id",
    "name": "name",
    "price": "price",
    "quantity": "quantity",
}

# סטטוסים של הזמנה "פעילה" - הזמנה שעוד לא הסתיימה
ACTIVE_ORDER_STATUSES: tuple[str, ...] = ("PENDING", "CONFIRMED", "SHIPPED")


def insert_product(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
    """מוסיפה מוצר ומחזירה את ה-ID שהמסד נתן לו."""
    cursor = conn.execute(
        """
        INSERT INTO products (name, description, category, price,
                              quantity, minimum_stock, created_at)
        VALUES (:name, :description, :category, :price,
                :quantity, :minimum_stock, :created_at)
        """,
        data,
    )
    return cursor.lastrowid


def select_all_products(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM products ORDER BY id").fetchall()


def select_product_by_id(conn: sqlite3.Connection, product_id: int) -> Optional[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()


def update_product(conn: sqlite3.Connection, product_id: int, data: dict[str, Any]) -> None:
    """מעדכנת את פרטי המוצר (לא את הכמות - היא משתנה רק דרך המלאי)."""
    conn.execute(
        """
        UPDATE products
        SET name = :name,
            description = :description,
            category = :category,
            price = :price,
            minimum_stock = :minimum_stock
        WHERE id = :id
        """,
        {**data, "id": product_id},
    )


def delete_product(conn: sqlite3.Connection, product_id: int) -> None:
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))


def count_active_orders_for_product(conn: sqlite3.Connection, product_id: int) -> int:
    """כמה הזמנות פעילות מכילות את המוצר. משמשת לחסימת מחיקה."""
    placeholders = ", ".join("?" for _ in ACTIVE_ORDER_STATUSES)
    row = conn.execute(
        f"""
        SELECT COUNT(DISTINCT o.id) AS active_count
        FROM order_items AS oi
        JOIN orders AS o ON o.id = oi.order_id
        WHERE oi.product_id = ?
          AND o.status IN ({placeholders})
        """,
        (product_id, *ACTIVE_ORDER_STATUSES),
    ).fetchone()
    return row["active_count"]


def search_products(
    conn: sqlite3.Connection,
    name: Optional[str] = None,
    category: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    sort_by: str = "id",
    descending: bool = False,
) -> list[sqlite3.Row]:
    """חיפוש, סינון ומיון מוצרים - כל הפרמטרים אופציונליים וניתנים לשילוב."""
    conditions: list[str] = []
    params: list[Any] = []

    if name:
        conditions.append("name LIKE ?")
        params.append(f"%{name}%")
    if category:
        conditions.append("category = ?")
        params.append(category)
    if min_price is not None:
        conditions.append("price >= ?")
        params.append(min_price)
    if max_price is not None:
        conditions.append("price <= ?")
        params.append(max_price)

    where_clause = " AND ".join(conditions) if conditions else "1 = 1"
    sort_column = PRODUCT_SORT_COLUMNS.get(sort_by, "id")
    direction = "DESC" if descending else "ASC"

    sql = f"SELECT * FROM products WHERE {where_clause} ORDER BY {sort_column} {direction}"
    return conn.execute(sql, params).fetchall()


def select_low_stock_products(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """מוצרים שהכמות שלהם מתחת לכמות המינימלית - הנמוכים ביותר קודם."""
    return conn.execute(
        """
        SELECT * FROM products
        WHERE quantity < minimum_stock
        ORDER BY quantity ASC
        """
    ).fetchall()

def select_product_by_name(
    conn: sqlite3.Connection, name: str, exclude_id: Optional[int] = None
) -> Optional[sqlite3.Row]:
    """
    מחפשת מוצר עם שם זהה, בלי הבדל בין אותיות גדולות לקטנות.
    exclude_id - בעדכון, מתעלמים מהמוצר עצמו (שמותר לו לשמור על השם שלו).
    """
    return conn.execute(
        "SELECT * FROM products WHERE LOWER(name) = LOWER(?) AND id != ?",
        (name, exclude_id if exclude_id is not None else -1),
    ).fetchone()