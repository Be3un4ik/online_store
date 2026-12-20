from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.catalog import ProductRead


# Создание заказа

class OrderCreate(BaseModel):
    delivery_address_id: int = Field(gt=0)

    payment_method: Literal[
        "card",
        "cash",
        "bank_transfer"
    ]


# Позиция заказа

class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    quantity: int
    unit_price: Decimal
    product: ProductRead


# Информация об оплате

class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    payment_id: int
    amount: Decimal
    payment_method: str
    status: str
    payment_date: datetime | None


# Информация о доставке

class DeliveryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    delivery_id: int
    delivery_status: str
    tracking_number: str | None
    delivery_date: datetime | None


# Полная информация о заказе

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


# Обновление статуса заказа

class OrderStatusUpdate(BaseModel):
    status: Literal[
        "confirmed",
        "processing",
        "shipped",
        "completed",
        "cancelled"
    ]


# Обновление статуса оплаты

class PaymentStatusUpdate(BaseModel):
    status: Literal[
        "paid",
        "failed",
        "refunded"
    ]


# Обновление статуса доставки

class DeliveryStatusUpdate(BaseModel):
    delivery_status: Literal[
        "shipped",
        "in_transit",
        "delivered"
    ]

    tracking_number: str | None = Field(
        default=None,
        max_length=100
    )
