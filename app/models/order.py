from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    Numeric,
    Identity,
    ForeignKey,
    ForeignKeyConstraint,
    CheckConstraint,
    PrimaryKeyConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Order(Base):
    __tablename__ = "orders"

    __table_args__ = (
        CheckConstraint(
            "status IN ('new', 'confirmed', 'processing', "
            "'shipped', 'completed', 'cancelled')",
            name="ck_order_status"
        ),
        ForeignKeyConstraint(
            ["delivery_address_id", "customer_id"],
            ["addresses.address_id", "addresses.customer_id"],
            ondelete="RESTRICT",
            name="fk_order_delivery_address_customer"
        ),
    )

    order_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.customer_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    delivery_address_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    order_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="new",
        nullable=False
    )

    customer: Mapped["Customer"] = relationship(
        back_populates="orders"
    )

    employee: Mapped["Employee | None"] = relationship(
        back_populates="orders"
    )

    delivery_address: Mapped["Address"] = relationship(
        back_populates="orders"
    )

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    payment: Mapped["Payment | None"] = relationship(
        back_populates="order"
    )

    delivery: Mapped["Delivery | None"] = relationship(
        back_populates="order"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    __table_args__ = (
        PrimaryKeyConstraint(
            "order_id",
            "product_id",
            name="pk_order_items"
        ),
        CheckConstraint(
            "quantity > 0",
            name="ck_order_item_quantity_positive"
        ),
        CheckConstraint(
            "unit_price > 0",
            name="ck_order_item_price_positive"
        ),
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.order_id", ondelete="CASCADE"),
        nullable=False
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    order: Mapped["Order"] = relationship(
        back_populates="items"
    )

    product: Mapped["Product"] = relationship(
        back_populates="order_items"
    )