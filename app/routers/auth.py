
from fastapi import (
    APIRouter,
    Depends,
    Form,
    Header,
    Request,
    HTTPException,
    status
)
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.auth.csrf import generate_csrf_token, validate_csrf_token
from app.auth.dependencies import get_current_user
from app.auth.permissions import require_roles
from app.core.security import verify_password
from app.models.user import UserAccount
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.user_service import UserService


router = APIRouter()

templates = Jinja2Templates(directory="app/templates")


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    csrf_token = generate_csrf_token(request)

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "request": request,
            "csrf_token": csrf_token
        }
    )


@router.post("/login")
def login(
    request: Request,
    db: Session = Depends(get_db),
    login: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...)
):
    validate_csrf_token(request, csrf_token)

    auth_service = AuthService(db)
    user = auth_service.authenticate(login, password)

    if user is None:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "request": request,
                "csrf_token": generate_csrf_token(request),
                "error": "invalid_credentials"
            },
            status_code=status.HTTP_401_UNAUTHORIZED
        )

    request.session.clear()
    request.session["user_id"] = user.user_id
    generate_csrf_token(request)

    return RedirectResponse(
        url="/",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/csrf-token")
def get_csrf_token(
    request: Request,
    current_user: UserAccount = Depends(get_current_user)
):
    token = request.session.get("csrf_token")

    if not token:
        token = generate_csrf_token(request)

    return {"csrf_token": token}


@router.post("/logout")
def logout(
    request: Request,
    csrf_token: str = Form(...),
    current_user: UserAccount = Depends(get_current_user)
):
    validate_csrf_token(request, csrf_token)

    request.session.clear()

    return RedirectResponse(
        url="/login",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/admin/users/{user_id}/block")
def block_user(
    user_id: int,
    request: Request,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("admin"))
):
    validate_csrf_token(request, csrf_token)

    user_repository = UserRepository(db)
    target_user = user_repository.get_by_id(user_id)

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    if target_user.user_id == current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot block yourself"
        )

    user_service = UserService(db)
    user_service.set_block_status(user_id, True)

    return {"message": "User blocked successfully"}


@router.post("/admin/users/{user_id}/unblock")
def unblock_user(
    user_id: int,
    request: Request,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("admin"))
):
    validate_csrf_token(request, csrf_token)

    user_service = UserService(db)
    user = user_service.set_block_status(user_id, False)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return {"message": "User unblocked successfully"}


@router.post("/change-password")
def change_password(
    request: Request,
    data: ChangePasswordRequest,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user)
):
    validate_csrf_token(request, csrf_token)

    if not verify_password(
        data.current_password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )

    user_service = UserService(db)
    user_service.change_password(
        current_user.user_id,
        data.new_password
    )

    request.session.clear()

    return {"message": "Password changed successfully"}
