from typing import Literal

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from schemas.data_schema import ImportResult
from services.data_transfer_service import DataTransferService

router = APIRouter(tags=["Import / Export"])
data_service = DataTransferService()

CSV_TYPE = "text/csv"
EXCEL_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


# ---------- ייבוא ----------

@router.post("/import/products", response_model=ImportResult)
def import_products(
    filename: str = Query("products.csv", description="CSV file inside data/import"),
) -> ImportResult:
    """ייבוא מוצרים מקובץ CSV. שורות לא תקינות מדולגות ומפורטות בתשובה."""
    return ImportResult(**data_service.import_products(filename))


@router.post("/import/customers", response_model=ImportResult)
def import_customers(
    filename: str = Query("customers.json", description="JSON file inside data/import"),
) -> ImportResult:
    """ייבוא לקוחות מקובץ JSON. שורות לא תקינות מדולגות ומפורטות בתשובה."""
    return ImportResult(**data_service.import_customers(filename))


# ---------- ייצוא ----------

@router.get("/export/products", response_class=FileResponse)
def export_products() -> FileResponse:
    """ייצוא רשימת המוצרים ל-CSV (נשמר ב-exports ומוחזר להורדה)."""
    path = data_service.export_products_csv()
    return FileResponse(path, media_type=CSV_TYPE, filename=path.name)


@router.get("/export/orders", response_class=FileResponse)
def export_orders() -> FileResponse:
    """ייצוא ההזמנות ל-Excel - גיליון הזמנות וגיליון פריטים."""
    path = data_service.export_orders_excel()
    return FileResponse(path, media_type=EXCEL_TYPE, filename=path.name)


@router.get("/export/reports/{report_name}", response_class=FileResponse)
def export_report(
    report_name: Literal["monthly-sales", "categories", "top-products"],
) -> FileResponse:
    """ייצוא דוח מכירות ל-CSV."""
    path = data_service.export_report_csv(report_name)
    return FileResponse(path, media_type=CSV_TYPE, filename=path.name)