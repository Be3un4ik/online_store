
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.auth.csrf import validate_csrf_token
from app.auth.permissions import require_roles
from app.db.session import get_db
from app.models.user import UserAccount
from app.schemas.supply import (
    SupplierCreate,
    SupplierRead,
    SupplyCreate,
    SupplyRead
)
from app.services.supply_service import SupplyService


router = APIRouter(prefix="/supplies", tags=["Supplies"])


def get_employee_id(user: UserAccount) -> int:
    if user.employee_id is None:
        raise HTTPException(
            status_code=403,
            detail="У аккаунта нет профиля сотрудника"
        )
    return user.employee_id


def handle_service_error(exc: ValueError):
    message = str(exc)

    if message in ("Поставка не найдена", "Поставщик не найден"):
        code = 404
    else:
        code = 400

    raise HTTPException(status_code=code, detail=message) from exc


@router.get(
    "/suppliers",
    response_model=list[SupplierRead]
)
def get_suppliers(
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("manager"))
):
    return SupplyService(db).get_all_suppliers()


@router.post(
    "/suppliers",
    response_model=SupplierRead,
    status_code=201
)
def create_supplier(
    data: SupplierCreate,
    request: Request,
    csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("manager"))
):
    validate_csrf_token(request, csrf_token)

    try:
        return SupplyService(db).create_supplier(data.model_dump())
    except ValueError as exc:
        handle_service_error(exc)


@router.get(
    "/",
    response_model=list[SupplyRead]
)
def get_supplies(
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("manager"))
):
    return SupplyService(db).get_all_supplies()


@router.post(
    "/",
    response_model=SupplyRead,
    status_code=201
)
def create_supply(
    data: SupplyCreate,
    request: Request,
    csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("manager"))
):
    validate_csrf_token(request, csrf_token)

    employee_id = get_employee_id(current_user)

    try:
        items_data = [
            item.model_dump()
            for item in data.items
        ]

        return SupplyService(db).create_supply(
            supplier_id=data.supplier_id,
            employee_id=employee_id,
            items_data=items_data
        )
    except ValueError as exc:
        handle_service_error(exc)


@router.get(
    "/{supply_id}",
    response_model=SupplyRead
)
def get_supply(
    supply_id: int,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("manager"))
):
    try:
        return SupplyService(db).get_supply(supply_id)
    except ValueError as exc:
        handle_service_error(exc)


@router.patch(
    "/{supply_id}/receive",
    response_model=SupplyRead
)
def receive_supply(
    supply_id: int,
    request: Request,
    csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("manager"))
):
    validate_csrf_token(request, csrf_token)

    try:
        return SupplyService(db).receive_supply(supply_id)
    except ValueError as exc:
        handle_service_error(exc)


@router.patch(
    "/{supply_id}/cancel",
    response_model=SupplyRead
)
def cancel_supply(
    supply_id: int,
    request: Request,
    csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("manager"))
):
    validate_csrf_token(request, csrf_token)

    try:
        return SupplyService(db).cancel_supply(supply_id)
    except ValueError as exc:
        handle_service_error(exc)
