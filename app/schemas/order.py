
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.catalog import ProductRead


class OrderCreate(BaseModel):
    delivery_address_id: int = Field(gt=0)
    payment_method: Literal["card", "cash", "bank_transfer"]


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    quantity: int
    unit_price: Decimal
    product: ProductRead


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    payment_id: int
    amount: Decimal
    payment_method: str
    status: str
    payment_date: datetime | None


class DeliveryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    delivery_id: int
    delivery_status: str
    tracking_number: str | None
    delivery_date: datetime | None


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_id: int
    customer_id: int
    employee_id: int | None
    delivery_address_id: int
    order_date: datetime
    status: str
    items: list[OrderItemRead]
    payment: PaymentRead | None
    delivery: DeliveryRead | None


# Схемы для изменения данных менеджером.

class OrderStatusUpdate(BaseModel):
    status: Literal[
        "confirmed",
        "processing",
        "shipped",
        "completed",
        "cancelled"
    ]


class PaymentStatusUpdate(BaseModel):
    status: Literal[
        "paid",
        "failed",
        "refunded"
    ]


class DeliveryStatusUpdate(BaseModel):
    delivery_status: Literal[
        "shipped",
        "in_transit",
        "delivered",
        "cancelled"
    ]
    tracking_number: str | None = Field(
        default=None,
        max_length=100
    )
