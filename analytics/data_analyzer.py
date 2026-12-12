from collections import Counter
from sqlite3 import Row
from typing import Any

import numpy as np
import pandas as pd

from models.order import OrderStatus

ORDER_COLUMNS = ["id", "customer_id", "total_price", "status", "created_at"]
ITEM_COLUMNS = [
    "order_id", "status", "created_at", "product_id", "product_name",
    "category", "quantity", "unit_price", "subtotal",
]


class DataAnalyzer:
    """ניתוח נתוני המכירות בעזרת Pandas ו-NumPy."""

    def __init__(self, orders: pd.DataFrame, items: pd.DataFrame) -> None:
        self._orders = orders
        self._items = items
        # החלטה 18: מכירות = כל ההזמנות חוץ מהמבוטלות
        self._sales_orders = orders[orders["status"] != OrderStatus.CANCELLED.value]
        self._sales_items = items[items["status"] != OrderStatus.CANCELLED.value]

    @classmethod
    def from_rows(cls, order_rows: list[Row], item_rows: list[Row]) -> "DataAnalyzer":
        """בונה את טבלאות ה-Pandas משורות שנשלפו מהמסד."""
        orders = pd.DataFrame([dict(row) for row in order_rows], columns=ORDER_COLUMNS)
        items = pd.DataFrame([dict(row) for row in item_rows], columns=ITEM_COLUMNS)
        orders["created_at"] = pd.to_datetime(orders["created_at"])
        items["created_at"] = pd.to_datetime(items["created_at"])
        return cls(orders, items)

    @property
    def has_sales(self) -> bool:
        """האם יש בכלל נתונים לניתוח."""
        return not self._sales_orders.empty

    # ---------- דוחות 1-3: סכומים וספירות ----------

    def total_sales(self) -> float:
        return round(float(self._sales_orders["total_price"].sum()), 2)

    def total_orders(self) -> int:
        return int(len(self._orders))

    def orders_by_status(self) -> dict[str, int]:
        counts = self._orders["status"].value_counts()
        return {status.value: int(counts.get(status.value, 0)) for status in OrderStatus}

    # ---------- דוח 7: ממוצע ההזמנה (NumPy) ----------

    def order_value_stats(self) -> dict[str, float]:
        """סטטיסטיקה על סכומי ההזמנות בעזרת NumPy."""
        values = self._sales_orders["total_price"].to_numpy(dtype=float)
        if values.size == 0:
            return {"average": 0.0, "median": 0.0, "std": 0.0, "min": 0.0, "max": 0.0}
        return {
            "average": round(float(np.mean(values)), 2),
            "median": round(float(np.median(values)), 2),
            "std": round(float(np.std(values)), 2),
            "min": round(float(np.min(values)), 2),
            "max": round(float(np.max(values)), 2),
        }

    # ---------- דוחות 4-5: מוצרים מובילים ----------

    def top_selling_products(self, limit: int = 5) -> list[dict[str, Any]]:
        """המוצרים הנמכרים ביותר לפי כמות - בעזרת Counter."""
        sold: Counter[str] = Counter()
        for name, quantity in zip(self._sales_items["product_name"], self._sales_items["quantity"]):
            sold[name] += int(quantity)

        # כמות יורדת, ובמקרה של שוויון - לפי שם, כדי שהסדר יהיה קבוע
        ranked = sorted(sold.items(), key=lambda pair: (-pair[1], pair[0]))
        return [{"product_name": name, "quantity_sold": qty} for name, qty in ranked[:limit]]

    def top_revenue_products(self, limit: int = 5) -> list[dict[str, Any]]:
        """המוצרים שהכניסו הכי הרבה כסף."""
        if self._sales_items.empty:
            return []
        revenue = (
            self._sales_items.groupby("product_name")["subtotal"]
            .sum()
            .sort_values(ascending=False)
            .head(limit)
        )
        return [{"product_name": name, "revenue": round(float(value), 2)} for name, value in revenue.items()]

    # ---------- דוח 6: מכירות לפי חודש ----------

    def monthly_sales(self) -> list[dict[str, Any]]:
        if not self.has_sales:
            return []
        months = self._sales_orders["created_at"].dt.to_period("M")
        monthly = self._sales_orders.groupby(months).agg(
            total_sales=("total_price", "sum"),
            orders_count=("id", "count"),
        )
        return [
            {
                "month": str(period),
                "total_sales": round(float(row.total_sales), 2),
                "orders_count": int(row.orders_count),
            }
            for period, row in monthly.iterrows()
        ]

    # ---------- דוח 9: הכנסות לפי קטגוריה ----------

    def revenue_by_category(self) -> list[dict[str, Any]]:
        if self._sales_items.empty:
            return []
        by_category = self._sales_items.groupby("category")["subtotal"].sum().sort_values(ascending=False)
        grand_total = by_category.sum()
        return [
            {
                "category": category,
                "revenue": round(float(value), 2),
                "share_percent": round(float(value / grand_total * 100), 1),
            }
            for category, value in by_category.items()
        ]

    # ---------- סיכום ----------

    def summary(self) -> dict[str, Any]:
        stats = self.order_value_stats()
        return {
            "has_data": self.has_sales,
            "total_sales": self.total_sales(),
            "total_orders": self.total_orders(),
            "sales_orders": int(len(self._sales_orders)),
            "average_order_value": stats["average"],
            "median_order_value": stats["median"],
            "orders_by_status": self.orders_by_status(),
        }