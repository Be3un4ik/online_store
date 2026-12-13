from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.models.user import UserAccount
from app.db.session import get_db
from app.repositories.user_repository import UserRepository


def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> UserAccount:
    user_id = request.session.get("user_id")

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    repository = UserRepository(db)
    user = repository.get_by_id(user_id)

    if user is None or user.is_blocked:
        request.session.clear()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    return user