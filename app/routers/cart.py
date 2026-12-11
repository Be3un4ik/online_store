
from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Request,
    status
)
from sqlalchemy.orm import Session

from app.auth.csrf import validate_csrf_token
from app.auth.permissions import require_roles
from app.db.session import get_db
from app.models.user import UserAccount
from app.schemas.cart import (
    CartRead,
    CartItemCreate,
    CartItemUpdate
)
from app.services.cart_service import CartService


router = APIRouter(
    prefix="/cart",
    tags=["Cart"]
)


def get_customer_id(user: UserAccount) -> int:
    if user.customer_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="У аккаунта нет профиля покупателя"
        )

    return user.customer_id


@router.get("", response_model=CartRead | None)
def get_cart(
    current_user: UserAccount = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):
    customer_id = get_customer_id(current_user)

    return CartService(db).get_cart(customer_id)


@router.post("/items", response_model=CartRead)
def add_cart_item(
    data: CartItemCreate,
    request: Request,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    current_user: UserAccount = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):
    validate_csrf_token(request, csrf_token)

    try:
        customer_id = get_customer_id(current_user)

        return CartService(db).add_item(
            customer_id=customer_id,
            product_id=data.product_id,
            quantity=data.quantity
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        ) from exc


@router.patch("/items/{product_id}", response_model=CartRead)
def update_cart_item(
    product_id: int,
    data: CartItemUpdate,
    request: Request,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    current_user: UserAccount = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):
    validate_csrf_token(request, csrf_token)

    try:
        customer_id = get_customer_id(current_user)

        return CartService(db).update_item(
            customer_id=customer_id,
            product_id=product_id,
            quantity=data.quantity
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        ) from exc


@router.delete("/items/{product_id}")
def remove_cart_item(
    product_id: int,
    request: Request,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    current_user: UserAccount = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):
    validate_csrf_token(request, csrf_token)

    try:
        customer_id = get_customer_id(current_user)

        CartService(db).remove_item(
            customer_id=customer_id,
            product_id=product_id
        )

        return {"message": "Товар удалён из корзины"}

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        ) from exc
