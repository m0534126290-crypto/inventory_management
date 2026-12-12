from pydantic import BaseModel


class SummaryResponse(BaseModel):
    has_data: bool
    total_sales: float
    total_orders: int
    sales_orders: int
    average_order_value: float
    median_order_value: float
    orders_by_status: dict[str, int]


class ProductQuantity(BaseModel):
    product_name: str
    quantity_sold: int


class ProductRevenue(BaseModel):
    product_name: str
    revenue: float


class TopProductsResponse(BaseModel):
    top_selling: list[ProductQuantity]
    top_revenue: list[ProductRevenue]


class MonthlySales(BaseModel):
    month: str
    total_sales: float
    orders_count: int


class CategorySales(BaseModel):
    category: str
    revenue: float
    share_percent: float