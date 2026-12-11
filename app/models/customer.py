from datetime import datetime

from sqlalchemy import Integer, String, DateTime, Identity, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Customer(Base):
    __tablename__ = "customers"

    customer_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    phone: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    registration_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    addresses: Mapped[list["Address"]] = relationship(
        back_populates="customer"
    )

    user_account: Mapped["UserAccount | None"] = relationship(
        back_populates="customer"
    )

    carts: Mapped[list["Cart"]] = relationship(
        back_populates="customer"
    )

    orders: Mapped[list["Order"]] = relationship(
        back_populates="customer"
    )

    reviews: Mapped[list["Review"]] = relationship(
        back_populates="customer"
    )