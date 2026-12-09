from typing import Optional

from fastapi import APIRouter, Query, Response, status

from models.customer import Customer
from schemas.customer_schema import CustomerCreate, CustomerResponse, CustomerUpdate
from services.customer_service import CustomerService

from routers.order_router import to_order_response
from schemas.order_schema import OrderResponse
from services.order_service import OrderManager

router = APIRouter(prefix="/customers", tags=["Customers"])
customer_service = CustomerService()
order_manager = OrderManager()


def to_response(customer: Customer) -> CustomerResponse:
    """ממירה אובייקט פנימי למודל התגובה."""
    return CustomerResponse(**customer.to_dict())


@router.get("", response_model=list[CustomerResponse])
def get_customers(
    name: Optional[str] = Query(None, description="Search by part of the full name"),
) -> list[CustomerResponse]:
    """כל הלקוחות, או חיפוש לפי שם (?name=...)."""
    return [to_response(c) for c in customer_service.get_customers(name)]


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: int) -> CustomerResponse:
    """הצגת לקוח לפי ID."""
    return to_response(customer_service.get_customer(customer_id))


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(data: CustomerCreate) -> CustomerResponse:
    """הוספת לקוח חדש."""
    return to_response(customer_service.create_customer(data))


@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(customer_id: int, data: CustomerUpdate) -> CustomerResponse:
    """עדכון חלקי של פרטי לקוח."""
    return to_response(customer_service.update_customer(customer_id, data))


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(customer_id: int) -> Response:
    """מחיקת לקוח - נחסמת אם יש לו הזמנות."""
    customer_service.delete_customer(customer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/{customer_id}/orders", response_model=list[OrderResponse])
def get_customer_orders(customer_id: int) -> list[OrderResponse]:
    """כל ההזמנות של לקוח מסוים, מהחדשה לישנה."""
    return [to_order_response(o) for o in order_manager.get_orders(customer_id=customer_id)]