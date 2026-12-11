
from sqlalchemy.orm import Session

from app.models.user import UserAccount
from app.repositories.user_repository import UserRepository
from app.core.security import hash_password


class UserService:
    def __init__(self, db: Session):
        self.repository = UserRepository(db)

    def set_block_status(
        self,
        user_id: int,
        is_blocked: bool
    ) -> UserAccount | None:
        user = self.repository.get_by_id(user_id)

        if user is None:
            return None

        return self.repository.update_block_status(
            user,
            is_blocked
        )

    def change_password(
        self,
        user: UserAccount,
        new_password: str
    ) -> UserAccount:
        password_hash = hash_password(new_password)

        return self.repository.update_password(
            user,
            password_hash
        )
