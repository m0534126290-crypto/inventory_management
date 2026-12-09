from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CustomerBase(BaseModel):
    """השדות המשותפים ליצירת לקוח ולתשובה."""
    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., max_length=254)
    phone: str = Field(..., max_length=20)


class CustomerCreate(CustomerBase):
    """מה שולחים כדי ליצור לקוח חדש - כל השדות חובה."""
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "full_name": "Sara Cohen",
                "email": "sara.cohen@gmail.com",
                "phone": "050-1234567",
            }
        },
    )


class CustomerUpdate(BaseModel):
    """עדכון חלקי: שולחים רק את השדות שמשתנים."""
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[str] = Field(None, max_length=254)
    phone: Optional[str] = Field(None, max_length=20)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"phone": "052-7654321"}},
    )


class CustomerResponse(CustomerBase):
    """מה שהשרת מחזיר על לקוח."""
    id: int
    created_at: str