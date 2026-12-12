import csv
import json
from pathlib import Path
from typing import Any, Callable

import pandas as pd
from pydantic import ValidationError

from schemas.customer_schema import CustomerCreate
from schemas.product_schema import ProductCreate
from services.customer_service import CustomerService
from services.order_service import OrderManager
from services.product_service import ProductService
from services.report_service import ReportGenerator
from utils.exceptions import AppError, ConflictError, InvalidDataError, NotFoundError
from utils.logger import get_logger

logger = get_logger("data_transfer")

BASE_DIR = Path(__file__).resolve().parent.parent
IMPORT_DIR = BASE_DIR / "data" / "import"
EXPORT_DIR = BASE_DIR / "exports"

PRODUCT_COLUMNS = ["name", "description", "category", "price", "quantity", "minimum_stock"]
REQUIRED_PRODUCT_COLUMNS = ["name", "category", "price", "quantity"]

# איזה דוח מכירות מייצאים לאיזה קובץ
REPORT_EXPORTS: dict[str, Callable[[ReportGenerator], list[dict[str, Any]]]] = {
    "monthly-sales": lambda reports: reports.monthly_sales(),
    "categories": lambda reports: reports.sales_by_category(),
    "top-products": lambda reports: reports.top_products(limit=20)["top_selling"],
}


def describe_error(error: Exception) -> str:
    """הופכת חריגה להסבר קצר וקריא עבור דוח הייבוא."""
    if isinstance(error, ValidationError):
        first = error.errors()[0]
        field = ".".join(str(part) for part in first["loc"]) or "row"
        return f"{field}: {first['msg']}"
    if isinstance(error, AppError):
        return error.message
    return str(error)


class DataTransferService:
    """ייבוא נתונים מקבצים וייצוא נתונים לקבצים."""

    def __init__(self) -> None:
        self._products = ProductService()
        self._customers = CustomerService()
        self._orders = OrderManager()
        self._reports = ReportGenerator()

    # ---------- עזר ----------

    @staticmethod
    def _resolve_import_file(filename: str, expected_suffix: str) -> Path:
        """בודקת את שם הקובץ ומחזירה את הנתיב המלא שלו בתיקיית data/import."""
        if Path(filename).name != filename:
            raise InvalidDataError("Give only a file name, without folders")
        if Path(filename).suffix.lower() != expected_suffix:
            raise InvalidDataError(f"Expected a {expected_suffix} file, got '{filename}'")

        path = IMPORT_DIR / filename
        if not path.is_file():
            raise NotFoundError(f"File '{filename}' was not found in data/import")
        return path

    @staticmethod
    def _save(write: Callable[[Path], None], filename: str) -> Path:
        """שומרת קובץ בתיקיית exports. אם הקובץ פתוח ב-Excel - מחזירה הודעה ברורה."""
        EXPORT_DIR.mkdir(exist_ok=True)
        path = EXPORT_DIR / filename
        try:
            write(path)
        except PermissionError:
            raise ConflictError(f"'{filename}' is open in another program - close it and try again")
        logger.info(f"Exported: exports/{filename}")
        return path

    @staticmethod
    def _result(filename: str, imported: int, errors: list[dict[str, Any]]) -> dict[str, Any]:
        logger.info(f"Imported {filename}: {imported} imported, {len(errors)} skipped")
        return {"file": filename, "imported": imported, "skipped": len(errors), "errors": errors}

    # ---------- ייבוא ----------

    def import_products(self, filename: str) -> dict[str, Any]:
        path = self._resolve_import_file(filename, ".csv")

        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            missing = [col for col in REQUIRED_PRODUCT_COLUMNS if col not in (reader.fieldnames or [])]
            if missing:
                raise InvalidDataError(f"Wrong CSV format - missing columns: {', '.join(missing)}")
            rows = list(reader)

        if not rows:
            raise InvalidDataError("The CSV file has no data rows")

        imported = 0
        errors: list[dict[str, Any]] = []
        for line_number, row in enumerate(rows, start=2):  # שורה 1 היא שורת הכותרות
            values = {
                key: value.strip()
                for key, value in row.items()
                if key in PRODUCT_COLUMNS and isinstance(value, str) and value.strip()
            }
            try:
                self._products.create_product(ProductCreate(**values))
                imported += 1
            except (ValidationError, AppError) as error:
                errors.append({"row": line_number, "reason": describe_error(error)})

        return self._result(filename, imported, errors)

    def import_customers(self, filename: str) -> dict[str, Any]:
        path = self._resolve_import_file(filename, ".json")

        try:
            with path.open(encoding="utf-8-sig") as file:
                data = json.load(file)
        except json.JSONDecodeError as error:
            raise InvalidDataError(f"Wrong JSON format: {error.msg} (line {error.lineno})")

        if not isinstance(data, list):
            raise InvalidDataError("The JSON file must contain a list of customers")
        if not data:
            raise InvalidDataError("The JSON file has no customers")

        imported = 0
        errors: list[dict[str, Any]] = []
        for index, item in enumerate(data, start=1):
            try:
                if not isinstance(item, dict):
                    raise InvalidDataError("Each customer must be a JSON object")
                self._customers.create_customer(CustomerCreate(**item))
                imported += 1
            except (ValidationError, AppError) as error:
                errors.append({"row": index, "reason": describe_error(error)})

        return self._result(filename, imported, errors)

    # ---------- ייצוא ----------

    def export_products_csv(self) -> Path:
        products = self._products.get_all_products()
        df = pd.DataFrame(
            [product.to_dict() for product in products],
            columns=["id", *PRODUCT_COLUMNS, "created_at", "is_low_stock"],
        )
        return self._save(lambda path: df.to_csv(path, index=False, encoding="utf-8-sig"), "products.csv")

    def export_orders_excel(self) -> Path:
        orders = self._orders.get_orders()

        orders_df = pd.DataFrame(
            [order.to_dict() for order in orders],
            columns=["id", "customer_id", "status", "created_at", "total_price"],
        )
        items_df = pd.DataFrame(
            [item.to_dict() for order in orders for item in order.items],
            columns=["order_id", "product_id", "product_name", "quantity", "unit_price", "subtotal"],
        )

        def write_excel(path: Path) -> None:
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                orders_df.to_excel(writer, sheet_name="Orders", index=False)
                items_df.to_excel(writer, sheet_name="Order Items", index=False)

        return self._save(write_excel, "orders.xlsx")

    def export_report_csv(self, report_name: str) -> Path:
        rows = REPORT_EXPORTS[report_name](self._reports)
        if not rows:
            raise NotFoundError("No sales data to export yet")

        df = pd.DataFrame(rows)
        filename = f"report_{report_name.replace('-', '_')}.csv"
        return self._save(lambda path: df.to_csv(path, index=False, encoding="utf-8-sig"), filename)