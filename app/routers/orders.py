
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
from app.schemas.order import (
    OrderCreate,
    OrderRead,
    OrderStatusUpdate,
    PaymentStatusUpdate,
    DeliveryStatusUpdate
)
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


def get_employee_id(current_user: UserAccount) -> int | None:
    if current_user.employee_id is not None:
        return current_user.employee_id

    if current_user.role.role_name == "admin":
        return None

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="У аккаунта отсутствует профиль сотрудника"
    )


def handle_service_error(exc: ValueError):
    message = str(exc)

    if message == "Заказ не найден":
        code = status.HTTP_404_NOT_FOUND
    else:
        code = status.HTTP_400_BAD_REQUEST

    raise HTTPException(
        status_code=code,
        detail=message
    ) from exc


# Маршруты покупателя.

@router.post(
    "",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED
)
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
        handle_service_error(exc)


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
        handle_service_error(exc)


# Маршруты менеджера.

@router.get(
    "/manager/all",
    response_model=list[OrderRead]
)
def get_all_orders(
    current_user: UserAccount = Depends(require_roles("manager", "admin")),
    db: Session = Depends(get_db)
):

    return OrderService(db).get_all_orders()


@router.get(
    "/manager/{order_id}",
    response_model=OrderRead
)
def get_manager_order(
    order_id: int,
    current_user: UserAccount = Depends(require_roles("manager", "admin")),
    db: Session = Depends(get_db)
):

    try:
        return OrderService(db).get_manager_order(order_id)

    except ValueError as exc:
        handle_service_error(exc)


@router.patch(
    "/manager/{order_id}/status",
    response_model=OrderRead
)
def update_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    request: Request,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    current_user: UserAccount = Depends(require_roles("manager", "admin")),
    db: Session = Depends(get_db)
):
    validate_csrf_token(request, csrf_token)

    try:
        employee_id = get_employee_id(current_user)

        return OrderService(db).update_order_status(
            order_id=order_id,
            new_status=data.status,
            employee_id=employee_id
        )

    except ValueError as exc:
        handle_service_error(exc)


@router.patch(
    "/manager/{order_id}/payment",
    response_model=OrderRead
)
def update_payment_status(
    order_id: int,
    data: PaymentStatusUpdate,
    request: Request,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    current_user: UserAccount = Depends(require_roles("manager", "admin")),
    db: Session = Depends(get_db)
):
    validate_csrf_token(request, csrf_token)

    try:
        employee_id = get_employee_id(current_user)

        return OrderService(db).update_payment_status(
            order_id=order_id,
            new_status=data.status,
            employee_id=employee_id
        )

    except ValueError as exc:
        handle_service_error(exc)


@router.patch(
    "/manager/{order_id}/delivery",
    response_model=OrderRead
)
def update_delivery_status(
    order_id: int,
    data: DeliveryStatusUpdate,
    request: Request,
    csrf_token: str = Header(..., alias="X-CSRF-Token"),
    current_user: UserAccount = Depends(require_roles("manager", "admin")),
    db: Session = Depends(get_db)
):
    validate_csrf_token(request, csrf_token)

    try:
        employee_id = get_employee_id(current_user)

        return OrderService(db).update_delivery_status(
            order_id=order_id,
            new_status=data.delivery_status,
            employee_id=employee_id,
            tracking_number=data.tracking_number
        )

    except ValueError as exc:
        handle_service_error(exc)
