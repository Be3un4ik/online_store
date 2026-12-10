from sqlalchemy import (
    Integer,
    String,
    Identity,
    ForeignKey,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Address(Base):
    __tablename__ = "addresses"

    __table_args__ = (
        UniqueConstraint(
            "address_id",
            "customer_id",
            name="uq_address_id_customer_id"
        ),
    )

    address_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.customer_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    country: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    street: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    house: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    apartment: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    postal_code: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    customer: Mapped["Customer"] = relationship(
        back_populates="addresses"
    )
    orders: Mapped[list["Order"]] = relationship(
        back_populates="delivery_address"
    )