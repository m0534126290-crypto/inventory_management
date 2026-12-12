"""
מילוי המערכת בנתונים לדוגמה: מוצרים, לקוחות, והזמנות על פני חצי שנה.
הרצה (כשהשרת כבוי ואחרי מחיקת data/inventory.db):
    python seed_data.py
"""
import random
from datetime import datetime, timedelta

from database.connection import db_transaction
from database.database_setup import create_tables
from models.order import OrderStatus
from schemas.customer_schema import CustomerCreate
from schemas.order_schema import OrderCreate, OrderItemCreate
from schemas.product_schema import ProductCreate
from services.customer_service import CustomerService
from services.order_service import OrderManager
from services.product_service import ProductService
from utils.exceptions import InsufficientStockError

random.seed(42)  # אותם נתונים "אקראיים" בכל הרצה

NUMBER_OF_ORDERS = 60
DAYS_BACK = 180

# (name, description, category, price, quantity, minimum_stock)
SAMPLE_PRODUCTS = [
    ("Electric Kettle", "1.7L stainless steel kettle", "Kitchen", 189.90, 40, 8),
    ("Toaster", "2-slice toaster with defrost", "Kitchen", 149.90, 30, 6),
    ("Blender", "600W blender, 1.5L jar", "Kitchen", 249.90, 25, 5),
    ("Hand Mixer", "5-speed hand mixer", "Kitchen", 199.90, 20, 5),
    ("Vacuum Cleaner", "2000W bagless vacuum", "Cleaning", 899.90, 15, 4),
    ("Cordless Vacuum", "Rechargeable stick vacuum", "Cleaning", 1299.90, 10, 3),
    ("Steam Iron", "2400W steam iron", "Cleaning", 229.90, 25, 5),
    ("LED Desk Lamp", "Adjustable LED desk lamp", "Lighting", 129.90, 35, 8),
    ("LED Bulb Pack", "Pack of 4 LED bulbs, 9W", "Lighting", 59.90, 60, 15),
    ("Rechargeable Flashlight", "USB rechargeable flashlight", "Lighting", 79.90, 30, 6),
    ("Standing Fan", "16-inch standing fan", "Climate", 249.90, 20, 5),
    ("Space Heater", "2000W fan heater", "Climate", 349.90, 15, 4),
    ("Oil Radiator", "11-fin oil radiator", "Climate", 499.90, 10, 3),
    ("Power Strip", "6-socket power strip with switch", "Accessories", 49.90, 50, 10),
    ("Extension Cord", "5m extension cord", "Accessories", 39.90, 50, 10),
    ("USB Charger", "Dual-port USB wall charger", "Accessories", 69.90, 40, 10),
]

# (full_name, email, phone)
SAMPLE_CUSTOMERS = [
    ("Sara Cohen", "sara.cohen@example.com", "050-1234567"),
    ("Rivka Levi", "rivka.levi@example.com", "052-2345678"),
    ("Leah Mizrahi", "leah.mizrahi@example.com", "054-3456789"),
    ("Rachel Friedman", "rachel.friedman@example.com", "053-4567890"),
    ("Chana Katz", "chana.katz@example.com", "058-5678901"),
    ("Miriam Weiss", "miriam.weiss@example.com", "02-6543210"),
    ("Esther Shapiro", "esther.shapiro@example.com", "03-7654321"),
    ("Devorah Klein", "devorah.klein@example.com", "050-8765432"),
]

# הסטטוס הסופי של כל הזמנה נבחר לפי המשקלות האלה (רוב ההזמנות נמסרו)
FINAL_STATUS_WEIGHTS = {
    OrderStatus.DELIVERED: 55,
    OrderStatus.CANCELLED: 20,
    OrderStatus.PENDING: 10,
    OrderStatus.SHIPPED: 8,
    OrderStatus.CONFIRMED: 7,
}

# המעברים שצריך לעשות כדי להגיע מ-PENDING לכל סטטוס סופי
STATUS_PATH = {
    OrderStatus.PENDING: [],
    OrderStatus.CONFIRMED: [OrderStatus.CONFIRMED],
    OrderStatus.SHIPPED: [OrderStatus.CONFIRMED, OrderStatus.SHIPPED],
    OrderStatus.DELIVERED: [OrderStatus.CONFIRMED, OrderStatus.SHIPPED, OrderStatus.DELIVERED],
}


def to_iso(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


def random_order_dates(count: int) -> list[datetime]:
    """תאריכים אקראיים בחצי השנה האחרונה, בשעות הפעילות של החנות, ממוינים מהישן לחדש."""
    now = datetime.now()
    dates = [
        (now - timedelta(days=random.randint(1, DAYS_BACK))).replace(
            hour=random.randint(9, 19), minute=random.randint(0, 59), second=0, microsecond=0
        )
        for _ in range(count)
    ]
    return sorted(dates)


def seed_products(service: ProductService, opening_date: datetime) -> list[int]:
    ids: list[int] = []
    for name, description, category, price, quantity, minimum in SAMPLE_PRODUCTS:
        product = service.create_product(ProductCreate(
            name=name, description=description, category=category,
            price=price, quantity=quantity, minimum_stock=minimum,
        ))
        ids.append(product.id)

    # המוצרים והמלאי ההתחלתי "נוצרו" ביום פתיחת החנות
    with db_transaction() as conn:
        conn.execute("UPDATE products SET created_at = ?", (to_iso(opening_date),))
        conn.execute("UPDATE inventory_transactions SET created_at = ?", (to_iso(opening_date),))
    return ids


def seed_customers(service: CustomerService, opening_date: datetime) -> list[int]:
    ids = [
        service.create_customer(CustomerCreate(full_name=name, email=email, phone=phone)).id
        for name, email, phone in SAMPLE_CUSTOMERS
    ]
    with db_transaction() as conn:
        conn.execute("UPDATE customers SET created_at = ?", (to_iso(opening_date),))
    return ids


def backdate_order(order_id: int, order_date: datetime) -> None:
    """מעבירה הזמנה (ואת תנועות המלאי שלה) לתאריך שבו היא 'באמת' נעשתה."""
    with db_transaction() as conn:
        conn.execute(
            "UPDATE orders SET created_at = ? WHERE id = ?",
            (to_iso(order_date), order_id),
        )
        conn.execute(
            "UPDATE inventory_transactions SET created_at = ? WHERE description = ?",
            (to_iso(order_date), f"Order #{order_id}"),
        )
        conn.execute(
            "UPDATE inventory_transactions SET created_at = ? WHERE description = ?",
            (to_iso(order_date + timedelta(hours=2)), f"Cancel order #{order_id}"),
        )


def seed_orders(manager: OrderManager, customer_ids: list[int], product_ids: list[int]) -> tuple[int, int]:
    created, skipped = 0, 0

    for order_date in random_order_dates(NUMBER_OF_ORDERS):
        chosen_products = random.sample(product_ids, k=random.randint(1, 3))
        data = OrderCreate(
            customer_id=random.choice(customer_ids),
            items=[OrderItemCreate(product_id=pid, quantity=random.randint(1, 3)) for pid in chosen_products],
        )

        try:
            order = manager.create_order(data)  # דרך המערכת עצמה: בודק מלאי ומוריד אותו
        except InsufficientStockError:
            skipped += 1
            continue

        final_status = random.choices(
            list(FINAL_STATUS_WEIGHTS), weights=list(FINAL_STATUS_WEIGHTS.values())
        )[0]

        if final_status == OrderStatus.CANCELLED:
            manager.cancel_order(order.id)  # מחזיר מלאי
        else:
            for status in STATUS_PATH[final_status]:
                manager.update_status(order.id, status)

        backdate_order(order.id, order_date)
        created += 1

    return created, skipped


def main() -> None:
    create_tables()

    product_service = ProductService()
    if product_service.get_all_products():
        print("The database already has data. Delete data/inventory.db and run again.")
        return

    opening_date = datetime.now() - timedelta(days=DAYS_BACK + 10)

    product_ids = seed_products(product_service, opening_date)
    customer_ids = seed_customers(CustomerService(), opening_date)
    created, skipped = seed_orders(OrderManager(), customer_ids, product_ids)

    print(
        f"\nDone: {len(product_ids)} products, {len(customer_ids)} customers, "
        f"{created} orders ({skipped} skipped - not enough stock)"
    )


if __name__ == "__main__":
    main()