from typing import Literal, Optional

from fastapi import APIRouter, Query, Response, status

from models.product import Product, ProductCategory
from schemas.product_schema import ProductCreate, ProductResponse, ProductUpdate
from services.product_service import ProductService

router = APIRouter(prefix="/products", tags=["Products"])
product_service = ProductService()


def to_response(product: Product) -> ProductResponse:
    """ממירה אובייקט פנימי למודל התגובה - לא מחזירים אובייקטים פנימיים ישירות."""
    return ProductResponse(**product.to_dict())


@router.get("", response_model=list[ProductResponse])
def get_all_products() -> list[ProductResponse]:
    """הצגת כל המוצרים."""
    return [to_response(p) for p in product_service.get_all_products()]


@router.get("/search", response_model=list[ProductResponse])
def search_products(
    name: Optional[str] = Query(None, description="Part of the product name"),
    category: Optional[ProductCategory] = Query(None),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    sort_by: Literal["id", "name", "price", "quantity"] = Query("id"),
    descending: bool = Query(False),
) -> list[ProductResponse]:
    """חיפוש לפי שם, סינון לפי קטגוריה וטווח מחירים, ומיון."""
    products = product_service.search_products(
        name=name,
        category=category,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by,
        descending=descending,
    )
    return [to_response(p) for p in products]


@router.get("/low-stock", response_model=list[ProductResponse])
def get_low_stock_products() -> list[ProductResponse]:
    """מוצרים שהמלאי שלהם מתחת לכמות המינימלית."""
    return [to_response(p) for p in product_service.get_low_stock_products()]


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int) -> ProductResponse:
    """הצגת מוצר לפי ID."""
    return to_response(product_service.get_product(product_id))


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(data: ProductCreate) -> ProductResponse:
    """הוספת מוצר חדש."""
    return to_response(product_service.create_product(data))


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, data: ProductUpdate) -> ProductResponse:
    """עדכון חלקי של פרטי מוצר (לא כולל כמות במלאי)."""
    return to_response(product_service.update_product(product_id, data))


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int) -> Response:
    """מחיקת מוצר - נחסמת אם הוא מופיע בהזמנה פעילה."""
    product_service.delete_product(product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)