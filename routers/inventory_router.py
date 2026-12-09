from typing import Optional

from fastapi import APIRouter, Query

from models.inventory_transaction import TransactionType
from models.product import Product
from schemas.inventory_schema import (
    InventoryItemResponse,
    StockChange,
    StockStatus,
    TransactionResponse,
)
from services.inventory_service import InventoryManager

router = APIRouter(prefix="/inventory", tags=["Inventory"])
inventory_manager = InventoryManager()


def to_item_response(product: Product, status: StockStatus) -> InventoryItemResponse:
    """ממירה מוצר + מצב מלאי לשורת תצוגת מלאי."""
    return InventoryItemResponse(
        product_id=product.id,
        product_name=product.name,
        category=product.category,
        quantity=product.quantity,
        minimum_stock=product.minimum_stock,
        status=status,
    )


@router.get("", response_model=list[InventoryItemResponse])
def get_inventory(
    status: Optional[StockStatus] = Query(None, description="Filter by stock status"),
) -> list[InventoryItemResponse]:
    """מצב המלאי. status=out_of_stock - מוצרים שאזלו, status=low_stock - מתחת למינימום."""
    return [to_item_response(product, s) for product, s in inventory_manager.get_inventory(status)]


@router.get("/transactions", response_model=list[TransactionResponse])
def get_transactions(
    product_id: Optional[int] = Query(None, gt=0),
    transaction_type: Optional[TransactionType] = Query(None),
) -> list[TransactionResponse]:
    """היסטוריית תנועות המלאי, מהחדשה לישנה."""
    history = inventory_manager.get_transactions(product_id, transaction_type)
    return [TransactionResponse(**item) for item in history]


@router.post("/{product_id}/add", response_model=InventoryItemResponse)
def add_stock(product_id: int, data: StockChange) -> InventoryItemResponse:
    """הוספת כמות למוצר קיים (סיבה חובה)."""
    product = inventory_manager.add_stock(product_id, data.quantity, data.description)
    return to_item_response(product, inventory_manager.get_stock_status(product))


@router.post("/{product_id}/remove", response_model=InventoryItemResponse)
def remove_stock(product_id: int, data: StockChange) -> InventoryItemResponse:
    """הפחתת כמות ממוצר קיים (סיבה חובה)."""
    product = inventory_manager.remove_stock(product_id, data.quantity, data.description)
    return to_item_response(product, inventory_manager.get_stock_status(product))