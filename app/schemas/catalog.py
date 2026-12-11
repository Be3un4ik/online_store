
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


# ---------- CATEGORY ----------

class CategoryCreate(BaseModel):
    category_name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class CategoryUpdate(BaseModel):
    category_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )
    description: str | None = None


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category_id: int
    category_name: str
    description: str | None


# ---------- BRAND ----------

class BrandCreate(BaseModel):
    brand_name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class BrandUpdate(BaseModel):
    brand_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )
    description: str | None = None


class BrandRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    brand_id: int
    brand_name: str
    description: str | None


# ---------- PRODUCT ----------

class ProductCreate(BaseModel):
    category_id: int
    brand_id: int | None = None

    sku: str = Field(min_length=1, max_length=50)
    product_name: str = Field(min_length=1, max_length=200)
    description: str | None = None

    price: Decimal = Field(gt=0)


class ProductUpdate(BaseModel):
    category_id: int | None = None
    brand_id: int | None = None

    sku: str | None = Field(
        default=None,
        min_length=1,
        max_length=50
    )
    product_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=200
    )
    description: str | None = None

    price: Decimal | None = Field(default=None, gt=0)


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    category_id: int
    brand_id: int | None

    sku: str
    product_name: str
    description: str | None

    price: Decimal
    stock_quantity: int
    is_active: bool
