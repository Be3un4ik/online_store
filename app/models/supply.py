from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    Numeric,
    Text,
    Identity,
    ForeignKey,
    CheckConstraint,
    PrimaryKeyConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    supplier_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    supplier_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    phone: Mapped[str] = mapped_column(
        String(20),
        nullable=True
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=True
    )

    address: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    supplies: Mapped[list["Supply"]] = relationship(
        back_populates="supplier"
    )


class Supply(Base):
    __tablename__ = "supplies"

    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'received', 'cancelled')",
            name="ck_supply_status"
        ),
    )

    supply_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.supplier_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    supply_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        nullable=False
    )

    supplier: Mapped["Supplier"] = relationship(
        back_populates="supplies"
    )

    employee: Mapped["Employee"] = relationship(
        back_populates="supplies"
    )

    items: Mapped[list["SupplyItem"]] = relationship(
        back_populates="supply",
        cascade="all, delete-orphan",
        passive_deletes=True
    )


class SupplyItem(Base):
    __tablename__ = "supply_items"

    __table_args__ = (
        PrimaryKeyConstraint(
            "supply_id",
            "product_id",
            name="pk_supply_items"
        ),
        CheckConstraint(
            "quantity > 0",
            name="ck_supply_item_quantity_positive"
        ),
        CheckConstraint(
            "purchase_price > 0",
            name="ck_supply_item_price_positive"
        ),
    )

    supply_id: Mapped[int] = mapped_column(
        ForeignKey("supplies.supply_id", ondelete="CASCADE"),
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

    purchase_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    supply: Mapped["Supply"] = relationship(
        back_populates="items"
    )

    product: Mapped["Product"] = relationship(
        back_populates="supply_items"
    )