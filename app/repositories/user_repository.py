
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.user import UserAccount


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_login(self, login: str) -> UserAccount | None:
        statement = (
            select(UserAccount)
            .where(UserAccount.login == login)
            .options(
                selectinload(UserAccount.role),
                selectinload(UserAccount.customer),
                selectinload(UserAccount.employee)
            )
        )

        return self.db.scalar(statement)

    def get_by_id(self, user_id: int) -> UserAccount | None:
        statement = (
            select(UserAccount)
            .where(UserAccount.user_id == user_id)
            .options(
                selectinload(UserAccount.role),
                selectinload(UserAccount.customer),
                selectinload(UserAccount.employee)
            )
        )

        return self.db.scalar(statement)

    def update_block_status(
        self,
        user: UserAccount,
        is_blocked: bool
    ) -> UserAccount:
        user.is_blocked = is_blocked
        self.db.commit()
        self.db.refresh(user)

        return user

    def update_password(
        self,
        user: UserAccount,
        password_hash: str
    ) -> UserAccount:
        user.password_hash = password_hash
        self.db.commit()
        self.db.refresh(user)

        return user
