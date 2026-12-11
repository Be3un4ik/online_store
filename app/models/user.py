from sqlalchemy import (
    Integer,
    String,
    Boolean,
    Identity,
    ForeignKey,
    CheckConstraint,
    DateTime,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class UserAccount(Base):
    __tablename__ = "user_accounts"

    __table_args__ = (
        CheckConstraint(
            "customer_id IS NULL OR employee_id IS NULL",
            name="ck_user_account_single_owner"
        ),
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    role_id: Mapped[int] = mapped_column(
        ForeignKey("roles.role_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    customer_id: Mapped[int | None] = mapped_column(
        ForeignKey("customers.customer_id", ondelete="RESTRICT"),
        unique=True,
        nullable=True
    )

    employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="RESTRICT"),
        unique=True,
        nullable=True
    )

    login: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    is_blocked: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    role: Mapped["Role"] = relationship(
        back_populates="users"
    )

    customer: Mapped["Customer | None"] = relationship(
        back_populates="user_account"
    )

    employee: Mapped["Employee | None"] = relationship(
        back_populates="user_account"
    )