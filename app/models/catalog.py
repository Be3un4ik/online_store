from decimal import Decimal

from sqlalchemy import (
    Integer,
    String,
    Text,
    Numeric,
    Boolean,
    Identity,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Category(Base):
    __tablename__ = "categories"

    category_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    category_name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    products: Mapped[list["Product"]] = relationship(
        back_populates="category"
    )


class Brand(Base):
    __tablename__ = "brands"

    brand_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    brand_name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    products: Mapped[list["Product"]] = relationship(
        back_populates="brand"
    )


class Product(Base):
    __tablename__ = "products"

    __table_args__ = (
        CheckConstraint(
            "price > 0",
            name="ck_product_price_positive"
        ),
        CheckConstraint(
            "stock_quantity >= 0",
            name="ck_product_stock_non_negative"
        ),
    )

    product_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.category_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    brand_id: Mapped[int | None] = mapped_column(
        ForeignKey("brands.brand_id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    sku: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    product_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    stock_quantity: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    category: Mapped["Category"] = relationship(
        back_populates="products"
    )

    brand: Mapped["Brand | None"] = relationship(
        back_populates="products"
    )

    cart_items: Mapped[list["CartItem"]] = relationship(
        back_populates="product"
    )

    order_items: Mapped[list["OrderItem"]] = relationship(
        back_populates="product"
    )

    supply_items: Mapped[list["SupplyItem"]] = relationship(
        back_populates="product"
    )

    reviews: Mapped[list["Review"]] = relationship(
        back_populates="product"
    )