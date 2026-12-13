
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# ---------- SUPPLIER ----------

class SupplierCreate(BaseModel):
    supplier_name: str = Field(min_length=1, max_length=200)
    phone: str | None = Field(default=None, max_length=20)
    email: str | None = Field(default=None, max_length=255)
    address: str | None = None


class SupplierUpdate(BaseModel):
    supplier_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=200
    )
    phone: str | None = Field(default=None, max_length=20)
    email: str | None = Field(default=None, max_length=255)
    address: str | None = None


class SupplierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    supplier_id: int
    supplier_name: str
    phone: str | None
    email: str | None
    address: str | None


# ---------- SUPPLY ITEMS ----------

class SupplyItemCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)
    purchase_price: Decimal = Field(gt=0)


class SupplyItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    quantity: int
    purchase_price: Decimal


# ---------- SUPPLY ----------

class SupplyCreate(BaseModel):
    supplier_id: int = Field(gt=0)
    items: list[SupplyItemCreate] = Field(min_length=1)


class SupplyStatusUpdate(BaseModel):
    status: Literal["cancelled"]


class SupplyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    supply_id: int
    supplier_id: int
    employee_id: int
    supply_date: datetime
    status: Literal["draft", "received", "cancelled"]
    items: list[SupplyItemRead]
