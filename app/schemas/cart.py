
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.catalog import ProductRead


class CartItemCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(default=1, gt=0, le=100)


class CartItemUpdate(BaseModel):
    quantity: int = Field(gt=0, le=100)


class CartItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    quantity: int
    added_at: datetime
    product: ProductRead


class CartRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cart_id: int
    customer_id: int
    created_at: datetime
    updated_at: datetime
    status: str
    items: list[CartItemRead]
