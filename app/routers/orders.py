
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
from app.schemas.order import OrderCreate, OrderRead
from app.services.order_service import OrderService


router = APIRouter(
    prefix="/orders",
    tags=["Orders"]
)


def get_customer_id(user: UserAccount) -> int:
    if user.customer_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="У аккаунта нет профиля покупателя"
        )

    return user.customer_id


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(
    data: OrderCreate,
    request: Request,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    current_user: UserAccount = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):
    validate_csrf_token(request, csrf_token)

    try:
        customer_id = get_customer_id(current_user)

        return OrderService(db).create_order(
            customer_id=customer_id,
            delivery_address_id=data.delivery_address_id,
            payment_method=data.payment_method
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        ) from exc


@router.get("", response_model=list[OrderRead])
def get_orders(
    current_user: UserAccount = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):
    customer_id = get_customer_id(current_user)

    return OrderService(db).get_customer_orders(customer_id)


@router.get("/{order_id}", response_model=OrderRead)
def get_order(
    order_id: int,
    current_user: UserAccount = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):
    try:
        customer_id = get_customer_id(current_user)

        return OrderService(db).get_customer_order(
            order_id=order_id,
            customer_id=customer_id
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        ) from exc
