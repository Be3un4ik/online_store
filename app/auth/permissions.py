
from fastapi import Depends, HTTPException, status

from app.auth.dependencies import get_current_user
from app.models.user import UserAccount
from app.auth.role_permissions import has_permission

def require_roles(*allowed_roles: str):
    def role_checker(
        current_user: UserAccount = Depends(get_current_user)
    ):
        user_role = current_user.role.role_name

        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        return current_user

    return role_checker


def require_permission(resource: str, action: str):
    def permission_checker(
        current_user: UserAccount = Depends(get_current_user)
    ):
        role_name = current_user.role.role_name

        if not has_permission(role_name, resource, action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        return current_user

    return permission_checker
