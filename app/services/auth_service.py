
from sqlalchemy.orm import Session

from app.models.user import UserAccount
from app.repositories.user_repository import UserRepository
from app.core.security import verify_password


class AuthService:
    def __init__(self, db: Session):
        self.user_repository = UserRepository(db)

    def authenticate(
        self,
        login: str,
        password: str
    ) -> UserAccount | None:

        login = login.strip()

        user = self.user_repository.get_by_login(login)

        if user is None:
            return None

        if user.is_blocked:
            return None

        if not verify_password(password, user.password_hash):
            return None

        return user
