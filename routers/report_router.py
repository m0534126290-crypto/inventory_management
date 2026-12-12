from fastapi import APIRouter, Query, Response

from schemas.inventory_schema import InventoryItemResponse
from schemas.report_schema import (
    CategorySales,
    MonthlySales,
    SummaryResponse,
    TopProductsResponse,
)
from routers.inventory_router import to_item_response
from services.inventory_service import InventoryManager
from services.report_service import ReportGenerator

router = APIRouter(prefix="/reports", tags=["Reports"])
report_generator = ReportGenerator()

PNG_RESPONSE = {200: {"content": {"image/png": {}}, "description": "PNG chart"}}


# ---------- דוחות (JSON) ----------

@router.get("/summary", response_model=SummaryResponse)
def get_summary() -> SummaryResponse:
    """סיכום: סך מכירות, מספר הזמנות, ממוצע וחציון, הזמנות לפי סטטוס."""
    return SummaryResponse(**report_generator.summary())


@router.get("/top-products", response_model=TopProductsResponse)
def get_top_products(limit: int = Query(5, ge=1, le=20)) -> TopProductsResponse:
    """המוצרים הנמכרים ביותר (כמות) ובעלי ההכנסות הגבוהות ביותר."""
    return TopProductsResponse(**report_generator.top_products(limit))


@router.get("/monthly-sales", response_model=list[MonthlySales])
def get_monthly_sales() -> list[MonthlySales]:
    """סך המכירות ומספר ההזמנות בכל חודש."""
    return [MonthlySales(**row) for row in report_generator.monthly_sales()]


@router.get("/categories", response_model=list[CategorySales])
def get_sales_by_category() -> list[CategorySales]:
    """סך ההכנסות לפי קטגוריה, כולל אחוז מהסך הכולל."""
    return [CategorySales(**row) for row in report_generator.sales_by_category()]


@router.get("/low-stock", response_model=list[InventoryItemResponse])
def get_low_stock() -> list[InventoryItemResponse]:
    """מוצרים שהמלאי שלהם מתחת לכמות המינימלית (כולל כאלה שאזלו)."""
    return [
        to_item_response(product, InventoryManager.get_stock_status(product))
        for product in report_generator.low_stock_products()
    ]


# ---------- גרפים (PNG) ----------

@router.get("/charts/top-products", response_class=Response, responses=PNG_RESPONSE)
def chart_top_products(limit: int = Query(5, ge=1, le=20)) -> Response:
    """גרף עמודות - המוצרים הנמכרים ביותר. נשמר גם ב-exports/charts."""
    return Response(content=report_generator.top_products_chart(limit), media_type="image/png")


@router.get("/charts/monthly-sales", response_class=Response, responses=PNG_RESPONSE)
def chart_monthly_sales() -> Response:
    """גרף קו - המכירות לפי חודשים. נשמר גם ב-exports/charts."""
    return Response(content=report_generator.monthly_sales_chart(), media_type="image/png")


@router.get("/charts/categories", response_class=Response, responses=PNG_RESPONSE)
def chart_categories() -> Response:
    """גרף עוגה - התפלגות ההכנסות לפי קטגוריות. נשמר גם ב-exports/charts."""
    return Response(content=report_generator.category_sales_chart(), media_type="image/png")