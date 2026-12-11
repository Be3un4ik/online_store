from datetime import datetime

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    Identity,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Delivery(Base):
    __tablename__ = "deliveries"

    __table_args__ = (
        CheckConstraint(
            "delivery_status IN "
            "('pending', 'shipped', 'in_transit', 'delivered', 'cancelled')",
            name="ck_delivery_status"
        ),
    )

    delivery_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.order_id", ondelete="RESTRICT"),
        unique=True,
        nullable=False
    )

    delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    delivery_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    tracking_number: Mapped[str | None] = mapped_column(
        String(100),
        unique=True,
        nullable=True
    )

    order: Mapped["Order"] = relationship(
        back_populates="delivery"
    )