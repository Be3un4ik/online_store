from sqlalchemy import Integer, String, Text, Identity
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Role(Base):
    __tablename__ = "roles"

    role_id: Mapped[int] = mapped_column(
        Integer,
        Identity(),
        primary_key=True
    )

    role_name: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    users: Mapped[list["UserAccount"]] = relationship(
        back_populates="role"
    )