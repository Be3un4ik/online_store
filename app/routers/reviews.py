
from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Request,
    Response,
    status
)
from sqlalchemy.orm import Session

from app.auth.csrf import validate_csrf_token
from app.auth.permissions import require_roles
from app.db.session import get_db
from app.models.user import UserAccount
from app.schemas.review import (
    ReviewCreate,
    ReviewRead,
    ReviewUpdate
)
from app.services.review_service import ReviewService


router = APIRouter(prefix="/reviews", tags=["Reviews"])


def get_customer_id(user: UserAccount) -> int:
    if user.customer_id is None:
        raise HTTPException(
            status_code=403,
            detail="У аккаунта нет профиля покупателя"
        )
    return user.customer_id


def handle_service_error(exc: ValueError):
    message = str(exc)

    if message == "Отзыв не найден":
        code = 404
    else:
        code = 400

    raise HTTPException(status_code=code, detail=message) from exc


# ---------- CUSTOMER ----------

@router.get(
    "/my",
    response_model=list[ReviewRead]
)
def get_my_reviews(
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("customer"))
):
    customer_id = get_customer_id(current_user)
    return ReviewService(db).get_customer_reviews(customer_id)


@router.get(
    "/product/{product_id}",
    response_model=list[ReviewRead]
)
def get_product_reviews(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("customer"))
):
    return ReviewService(db).get_product_reviews(product_id)


@router.post(
    "/",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED
)
def create_review(
    data: ReviewCreate,
    request: Request,
    csrf_token: str | None = Header(
        default=None,
        alias="X-CSRF-Token"
    ),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("customer"))
):
    validate_csrf_token(request, csrf_token)
    customer_id = get_customer_id(current_user)

    try:
        return ReviewService(db).create_review(
            customer_id=customer_id,
            product_id=data.product_id,
            rating=data.rating,
            comment=data.comment
        )
    except ValueError as exc:
        handle_service_error(exc)


@router.patch(
    "/{review_id}",
    response_model=ReviewRead
)
def update_review(
    review_id: int,
    data: ReviewUpdate,
    request: Request,
    csrf_token: str | None = Header(
        default=None,
        alias="X-CSRF-Token"
    ),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("customer"))
):
    validate_csrf_token(request, csrf_token)
    customer_id = get_customer_id(current_user)

    try:
        return ReviewService(db).update_review(
            review_id=review_id,
            customer_id=customer_id,
            rating=data.rating,
            comment=data.comment
        )
    except ValueError as exc:
        handle_service_error(exc)


@router.delete(
    "/{review_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_review(
    review_id: int,
    request: Request,
    csrf_token: str | None = Header(
        default=None,
        alias="X-CSRF-Token"
    ),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("customer"))
):
    validate_csrf_token(request, csrf_token)
    customer_id = get_customer_id(current_user)

    try:
        ReviewService(db).delete_review(
            review_id=review_id,
            customer_id=customer_id
        )
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except ValueError as exc:
        handle_service_error(exc)


# ---------- MANAGER ----------

@router.get(
    "/manager/all",
    response_model=list[ReviewRead]
)
def get_all_reviews(
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("manager"))
):
    return ReviewService(db).get_all_reviews()
