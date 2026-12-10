from datetime import datetime

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    Identity,
    ForeignKey,
    CheckConstraint,
    PrimaryKeyConstraint,
    Index,
    text,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Cart(Base):
    __tablename__ = "carts"

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'converted', 'abandoned')",
            name="ck_cart_status"
        ),
        Index(
            "uq_cart_active_customer",
            "customer_id",
            unique=True,
            postgresql_where=text("status = 'active'")
        ),
    )

    cart_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.customer_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False
    )

    customer: Mapped["Customer"] = relationship(
        back_populates="carts"
    )

    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart"
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    __table_args__ = (
        PrimaryKeyConstraint(
            "cart_id",
            "product_id",
            name="pk_cart_items"
        ),
        CheckConstraint(
            "quantity > 0",
            name="ck_cart_item_quantity_positive"
        ),
    )

    cart_id: Mapped[int] = mapped_column(
        ForeignKey("carts.cart_id", ondelete="CASCADE"),
        nullable=False
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )

    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    cart: Mapped["Cart"] = relationship(
        back_populates="items"
    )

    product: Mapped["Product"] = relationship(
        back_populates="cart_items"
    )