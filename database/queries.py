import sqlite3
from typing import Any, Optional
from typing import Any, Iterator, Optional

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


# ============================================================
#                         CUSTOMERS
# ============================================================


def insert_customer(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
    """מוסיפה לקוח ומחזירה את ה-ID שהמסד נתן לו."""
    cursor = conn.execute(
        """
        INSERT INTO customers (full_name, email, phone, created_at)
        VALUES (:full_name, :email, :phone, :created_at)
        """,
        data,
    )
    return cursor.lastrowid


def select_all_customers(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM customers ORDER BY id").fetchall()


def select_customer_by_id(conn: sqlite3.Connection, customer_id: int) -> Optional[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()


def select_customer_by_email(
    conn: sqlite3.Connection, email: str, exclude_id: Optional[int] = None
) -> Optional[sqlite3.Row]:
    """
    מחפשת לקוח עם אותו מייל, בלי הבדל בין אותיות גדולות לקטנות.
    exclude_id - בעדכון, מתעלמים מהלקוח עצמו.
    """
    return conn.execute(
        "SELECT * FROM customers WHERE LOWER(email) = LOWER(?) AND id != ?",
        (email, exclude_id if exclude_id is not None else -1),
    ).fetchone()


def search_customers_by_name(conn: sqlite3.Connection, name: str) -> list[sqlite3.Row]:
    """חיפוש חלקי לפי שם, בלי הבדל בין אותיות גדולות לקטנות."""
    return conn.execute(
        "SELECT * FROM customers WHERE full_name LIKE ? ORDER BY full_name",
        (f"%{name}%",),
    ).fetchall()


def update_customer(conn: sqlite3.Connection, customer_id: int, data: dict[str, Any]) -> None:
    conn.execute(
        """
        UPDATE customers
        SET full_name = :full_name,
            email = :email,
            phone = :phone
        WHERE id = :id
        """,
        {**data, "id": customer_id},
    )


def delete_customer(conn: sqlite3.Connection, customer_id: int) -> None:
    conn.execute("DELETE FROM customers WHERE id = ?", (customer_id,))


def count_orders_for_customer(conn: sqlite3.Connection, customer_id: int) -> int:
    """כמה הזמנות יש ללקוח (בכל סטטוס). משמשת לחסימת מחיקה."""
    row = conn.execute(
        "SELECT COUNT(*) AS orders_count FROM orders WHERE customer_id = ?",
        (customer_id,),
    ).fetchone()
    return row["orders_count"]

# ============================================================
#                         INVENTORY
# ============================================================


def change_product_quantity(conn: sqlite3.Connection, product_id: int, delta: int) -> None:
    """
    משנה את הכמות במלאי בהפרש (delta): חיובי מוסיף, שלילי מוריד.
    החישוב נעשה בתוך המסד עצמו - quantity = quantity + delta.
    """
    conn.execute(
        "UPDATE products SET quantity = quantity + ? WHERE id = ?",
        (delta, product_id),
    )


def insert_inventory_transaction(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
    cursor = conn.execute(
        """
        INSERT INTO inventory_transactions
            (product_id, transaction_type, quantity, created_at, description)
        VALUES
            (:product_id, :transaction_type, :quantity, :created_at, :description)
        """,
        data,
    )
    return cursor.lastrowid


def iter_transactions(
    conn: sqlite3.Connection,
    product_id: Optional[int] = None,
    transaction_type: Optional[str] = None,
    batch_size: int = 100,
) -> Iterator[sqlite3.Row]:
    """
    Generator: מחזיר את תנועות המלאי בהדרגה, מנה אחרי מנה,
    במקום לטעון את כל ההיסטוריה לזיכרון בבת אחת.
    כל שורה כוללת גם את שם המוצר (JOIN).
    """
    conditions: list[str] = []
    params: list[Any] = []

    if product_id is not None:
        conditions.append("t.product_id = ?")
        params.append(product_id)
    if transaction_type:
        conditions.append("t.transaction_type = ?")
        params.append(transaction_type)

    where_clause = " AND ".join(conditions) if conditions else "1 = 1"

    cursor = conn.execute(
        f"""
        SELECT t.*, p.name AS product_name
        FROM inventory_transactions AS t
        JOIN products AS p ON p.id = t.product_id
        WHERE {where_clause}
        ORDER BY t.created_at DESC, t.id DESC
        """,
        params,
    )

    while True:
        batch = cursor.fetchmany(batch_size)
        if not batch:
            break
        yield from batch


# ============================================================
#                          ORDERS
# ============================================================


def insert_order(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
    """מוסיפה הזמנה (בלי הפריטים) ומחזירה את ה-ID שלה."""
    cursor = conn.execute(
        """
        INSERT INTO orders (customer_id, total_price, status, created_at)
        VALUES (:customer_id, :total_price, :status, :created_at)
        """,
        data,
    )
    return cursor.lastrowid


def insert_order_item(conn: sqlite3.Connection, order_id: int, data: dict[str, Any]) -> int:
    """מוסיפה פריט אחד להזמנה."""
    cursor = conn.execute(
        """
        INSERT INTO order_items
            (order_id, product_id, product_name, quantity, unit_price, subtotal)
        VALUES
            (:order_id, :product_id, :product_name, :quantity, :unit_price, :subtotal)
        """,
        {**data, "order_id": order_id},
    )
    return cursor.lastrowid


def select_order_by_id(conn: sqlite3.Connection, order_id: int) -> Optional[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM orders WHERE id = ?", (order_id,)
    ).fetchone()


def select_order_items(conn: sqlite3.Connection, order_id: int) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM order_items WHERE order_id = ? ORDER BY id",
        (order_id,),
    ).fetchall()


def search_orders(
    conn: sqlite3.Connection,
    customer_id: Optional[int] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> list[sqlite3.Row]:
    """
    הזמנות עם סינון אופציונלי: לפי לקוח, סטטוס וטווח תאריכים (כולל שני הקצוות).
    התאריכים בפורמט YYYY-MM-DD. מהחדשה לישנה.
    """
    conditions: list[str] = []
    params: list[Any] = []

    if customer_id is not None:
        conditions.append("customer_id = ?")
        params.append(customer_id)
    if status:
        conditions.append("status = ?")
        params.append(status)
    if date_from:
        conditions.append("DATE(created_at) >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("DATE(created_at) <= ?")
        params.append(date_to)

    where_clause = " AND ".join(conditions) if conditions else "1 = 1"

    return conn.execute(
        f"SELECT * FROM orders WHERE {where_clause} ORDER BY created_at DESC, id DESC",
        params,
    ).fetchall()


def update_order_status(conn: sqlite3.Connection, order_id: int, status: str) -> None:
    conn.execute(
        "UPDATE orders SET status = ? WHERE id = ?",
        (status, order_id),
    )

    # ============================================================
#                          REPORTS
# ============================================================


def select_orders_for_report(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """כל ההזמנות (כולל מבוטלות) - לניתוח."""
    return conn.execute(
        "SELECT id, customer_id, total_price, status, created_at FROM orders ORDER BY created_at"
    ).fetchall()


def select_sales_items(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """
    כל הפריטים בהזמנות, יחד עם הסטטוס והתאריך של ההזמנה והקטגוריה של המוצר.
    LEFT JOIN - כדי שפריטים של מוצרים שנמחקו לא ייעלמו מהדוחות.
    """
    return conn.execute(
        """
        SELECT oi.order_id,
               o.status,
               o.created_at,
               oi.product_id,
               oi.product_name,
               COALESCE(p.category, 'Unknown') AS category,
               oi.quantity,
               oi.unit_price,
               oi.subtotal
        FROM order_items AS oi
        JOIN orders AS o ON o.id = oi.order_id
        LEFT JOIN products AS p ON p.id = oi.product_id
        ORDER BY o.created_at
        """
    ).fetchall()