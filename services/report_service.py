from typing import Any

from analytics import charts
from analytics.data_analyzer import DataAnalyzer
from database import queries
from database.connection import db_transaction
from models.product import Product
from utils.exceptions import NotFoundError
from utils.logger import get_logger, log_execution_time

logger = get_logger("reports")


class ReportGenerator:
    """הפקת דוחות וגרפים מנתוני העסק."""

    @log_execution_time
    def _load_analyzer(self) -> DataAnalyzer:
        """שולפת את כל הנתונים הדרושים ובונה מהם DataAnalyzer."""
        with db_transaction() as conn:
            order_rows = queries.select_orders_for_report(conn)
            item_rows = queries.select_sales_items(conn)
        return DataAnalyzer.from_rows(order_rows, item_rows)

    @staticmethod
    def _require_sales(analyzer: DataAnalyzer) -> None:
        """אי אפשר לצייר גרף בלי נתונים - מחזירים 404 עם הסבר."""
        if not analyzer.has_sales:
            raise NotFoundError("No sales data available yet - create some orders first")

    # ---------- דוחות ----------

    def summary(self) -> dict[str, Any]:
        return self._load_analyzer().summary()

    def top_products(self, limit: int) -> dict[str, Any]:
        analyzer = self._load_analyzer()
        return {
            "top_selling": analyzer.top_selling_products(limit),
            "top_revenue": analyzer.top_revenue_products(limit),
        }

    def monthly_sales(self) -> list[dict[str, Any]]:
        return self._load_analyzer().monthly_sales()

    def sales_by_category(self) -> list[dict[str, Any]]:
        return self._load_analyzer().revenue_by_category()

    def low_stock_products(self) -> list[Product]:
        with db_transaction() as conn:
            rows = queries.select_low_stock_products(conn)
        return [Product.from_row(row) for row in rows]

    # ---------- גרפים ----------

    def top_products_chart(self, limit: int) -> bytes:
        analyzer = self._load_analyzer()
        self._require_sales(analyzer)
        logger.info("Chart generated: top_products.png")
        return charts.top_products_chart(analyzer.top_selling_products(limit))

    def monthly_sales_chart(self) -> bytes:
        analyzer = self._load_analyzer()
        self._require_sales(analyzer)
        logger.info("Chart generated: monthly_sales.png")
        return charts.monthly_sales_chart(analyzer.monthly_sales())

    def category_sales_chart(self) -> bytes:
        analyzer = self._load_analyzer()
        self._require_sales(analyzer)
        logger.info("Chart generated: category_sales.png")
        return charts.category_sales_chart(analyzer.revenue_by_category())