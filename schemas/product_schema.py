from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from models.product import ProductCategory


class ProductBase(BaseModel):
    """השדות המשותפים ליצירת מוצר ולתשובה."""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field("", max_length=500)
    category: ProductCategory
    price: float = Field(..., ge=0)
    minimum_stock: int = Field(0, ge=0)


class ProductCreate(ProductBase):
    """מה שולחים כדי ליצור מוצר חדש - כולל כמות התחלתית במלאי."""
    quantity: int = Field(..., ge=0)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "name": "Electric Kettle",
                "description": "1.7L stainless steel kettle",
                "category": "Kitchen",
                "price": 189.90,
                "quantity": 15,
                "minimum_stock": 5,
            }
        },
    )


class ProductUpdate(BaseModel):
    """עדכון חלקי: כל השדות אופציונליים. אין כאן quantity - הכמות משתנה רק דרך המלאי."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    category: Optional[ProductCategory] = None
    price: Optional[float] = Field(None, ge=0)
    minimum_stock: Optional[int] = Field(None, ge=0)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"price": 179.90, "minimum_stock": 8}},
    )


class ProductResponse(ProductBase):
    """מה שהשרת מחזיר על מוצר."""
    id: int
    quantity: int
    created_at: str
    is_low_stock: bool