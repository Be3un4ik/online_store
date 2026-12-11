
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.permissions import require_permission
from app.db.session import get_db
from app.models.user import UserAccount
from app.repositories.catalog_repository import CatalogRepository
from app.schemas.catalog import (
    CategoryRead,
    CategoryCreate,
    CategoryUpdate,
    BrandRead,
    BrandCreate,
    BrandUpdate,
    ProductRead,
    ProductCreate,
    ProductUpdate
)
from app.services.catalog_service import CatalogService


router = APIRouter(
    prefix="/catalog",
    tags=["Catalog"]
)


@router.get("/products", response_model=list[ProductRead])
def get_products(
    search: str | None = None,
    category_id: int | None = Query(default=None, gt=0),
    brand_id: int | None = Query(default=None, gt=0),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    sort_by: Literal["name", "price", "stock"] = "name",
    descending: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: UserAccount = Depends(
        require_permission("products", "read")
    ),
    db: Session = Depends(get_db)
):
    service = CatalogService(db)

    return service.get_products(
        search=search,
        category_id=category_id,
        brand_id=brand_id,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by,
        descending=descending,
        page=page,
        page_size=page_size
    )


@router.get("/categories", response_model=list[CategoryRead])
def get_categories(
    current_user: UserAccount = Depends(
        require_permission("categories", "read")
    ),
    db: Session = Depends(get_db)
):
    repository = CatalogRepository(db)
    return repository.get_categories()


@router.get("/brands", response_model=list[BrandRead])
def get_brands(
    current_user: UserAccount = Depends(
        require_permission("brands", "read")
    ),
    db: Session = Depends(get_db)
):
    repository = CatalogRepository(db)
    return repository.get_brands()


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(
    data: ProductCreate,
    current_user: UserAccount = Depends(
        require_permission("products", "create")
    ),
    db: Session = Depends(get_db)
):
    service = CatalogService(db)

    try:
        return service.create_product(
            data.model_dump()
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

@router.patch("/products/{product_id}", response_model=ProductRead)
def update_product(
    product_id: int,
    data: ProductUpdate,
    current_user: UserAccount = Depends(
        require_permission("products", "update")
    ),
    db: Session = Depends(get_db)
):
    service = CatalogService(db)

    try:
        update_data = data.model_dump(exclude_unset=True)

        return service.update_product(
            product_id,
            update_data
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

@router.delete("/products/{product_id}", response_model=ProductRead)
def deactivate_product(
    product_id: int,
    current_user: UserAccount = Depends(
        require_permission("products", "delete")
    ),
    db: Session = Depends(get_db)
):
    service = CatalogService(db)

    try:
        return service.deactivate_product(product_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

# ---------- CATEGORY CRUD ----------

@router.post(
    "/categories",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED
)
def create_category(
    data: CategoryCreate,
    current_user: UserAccount = Depends(
        require_permission("categories", "create")
    ),
    db: Session = Depends(get_db)
):
    try:
        return CatalogService(db).create_category(data.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.patch("/categories/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: int,
    data: CategoryUpdate,
    current_user: UserAccount = Depends(
        require_permission("categories", "update")
    ),
    db: Session = Depends(get_db)
):
    try:
        return CatalogService(db).update_category(
            category_id,
            data.model_dump(exclude_unset=True)
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.delete("/categories/{category_id}")
def delete_category(
    category_id: int,
    current_user: UserAccount = Depends(
        require_permission("categories", "delete")
    ),
    db: Session = Depends(get_db)
):
    try:
        CatalogService(db).delete_category(category_id)
        return {"message": "Категория удалена"}
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# ---------- BRAND CRUD ----------

@router.post(
    "/brands",
    response_model=BrandRead,
    status_code=status.HTTP_201_CREATED
)
def create_brand(
    data: BrandCreate,
    current_user: UserAccount = Depends(
        require_permission("brands", "create")
    ),
    db: Session = Depends(get_db)
):
    try:
        return CatalogService(db).create_brand(data.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.patch("/brands/{brand_id}", response_model=BrandRead)
def update_brand(
    brand_id: int,
    data: BrandUpdate,
    current_user: UserAccount = Depends(
        require_permission("brands", "update")
    ),
    db: Session = Depends(get_db)
):
    try:
        return CatalogService(db).update_brand(
            brand_id,
            data.model_dump(exclude_unset=True)
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.delete("/brands/{brand_id}")
def delete_brand(
    brand_id: int,
    current_user: UserAccount = Depends(
        require_permission("brands", "delete")
    ),
    db: Session = Depends(get_db)
):
    try:
        CatalogService(db).delete_brand(brand_id)
        return {"message": "Бренд удалён"}
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
