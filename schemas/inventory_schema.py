from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from models.inventory_transaction import TransactionType
from models.product import ProductCategory


class StockStatus(StrEnum):
    """מצב המלאי של מוצר."""
    IN_STOCK = "in_stock"
    LOW_STOCK = "low_stock"
    OUT_OF_STOCK = "out_of_stock"


class StockChange(BaseModel):
    """גוף הבקשה להוספה או הפחתה של מלאי."""
    quantity: int = Field(..., gt=0)
    description: str = Field(..., min_length=2, max_length=200)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {"quantity": 10, "description": "New shipment from supplier"}
        },
    )


class InventoryItemResponse(BaseModel):
    """שורה אחת בתצוגת מצב המלאי."""
    product_id: int
    product_name: str
    category: ProductCategory
    quantity: int
    minimum_stock: int
    status: StockStatus


class TransactionResponse(BaseModel):
    """תנועה אחת בהיסטוריית המלאי."""
    id: int
    product_id: int
    product_name: str
    transaction_type: TransactionType
    quantity: int
    signed_quantity: int
    description: str
    created_at: str