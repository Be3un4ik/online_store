
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalog import Category, Brand, Product


class CatalogRepository:
    def __init__(self, db: Session):
        self.db = db

    # ---------- CATEGORY ----------

    def get_category(self, category_id: int) -> Category | None:
        statement = select(Category).where(
            Category.category_id == category_id
        )
        return self.db.scalar(statement)

    def get_categories(self) -> list[Category]:
        statement = select(Category).order_by(
            Category.category_name
        )
        return list(self.db.scalars(statement).all())

    def create_category(self, category: Category) -> Category:
        self.db.add(category)
        self.db.flush()
        return category

    # ---------- BRAND ----------

    def get_brand(self, brand_id: int) -> Brand | None:
        statement = select(Brand).where(
            Brand.brand_id == brand_id
        )
        return self.db.scalar(statement)

    def get_brands(self) -> list[Brand]:
        statement = select(Brand).order_by(
            Brand.brand_name
        )
        return list(self.db.scalars(statement).all())

    def create_brand(self, brand: Brand) -> Brand:
        self.db.add(brand)
        self.db.flush()
        return brand

    # ---------- PRODUCT ----------

    def get_product(self, product_id: int) -> Product | None:
        statement = select(Product).where(
            Product.product_id == product_id
        )
        return self.db.scalar(statement)

    def get_products(
            self,
            active_only: bool = True,
            search: str | None = None,
            category_id: int | None = None,
            brand_id: int | None = None,
            min_price: float | None = None,
            max_price: float | None = None,
            sort_by: str = "name",
            descending: bool = False,
            offset: int = 0,
            limit: int = 20
    ) -> list[Product]:

        statement = select(Product)

        if active_only:
            statement = statement.where(Product.is_active.is_(True))

        if search:
            statement = statement.where(
                Product.product_name.ilike(f"%{search}%")
            )

        if category_id is not None:
            statement = statement.where(Product.category_id == category_id)

        if brand_id is not None:
            statement = statement.where(Product.brand_id == brand_id)

        if min_price is not None:
            statement = statement.where(Product.price >= min_price)

        if max_price is not None:
            statement = statement.where(Product.price <= max_price)

        sort_columns = {
            "name": Product.product_name,
            "price": Product.price,
            "stock": Product.stock_quantity,
        }

        sort_column = sort_columns.get(sort_by, Product.product_name)

        if descending:
            sort_column = sort_column.desc()
        else:
            sort_column = sort_column.asc()

        statement = statement.order_by(sort_column)
        statement = statement.offset(offset).limit(limit)

        return list(self.db.scalars(statement).all())

    def create_product(self, product: Product) -> Product:
        self.db.add(product)
        self.db.flush()
        return product

    def update_product(self, product: Product) -> Product:
        self.db.flush()
        return product

    def deactivate_product(self, product: Product) -> Product:
        product.is_active = False
        self.db.flush()
        return product

    def update_category(self, category: Category) -> Category:
        self.db.flush()
        return category

    def update_brand(self, brand: Brand) -> Brand:
        self.db.flush()
        return brand

    def delete_category(self, category: Category) -> None:
        self.db.delete(category)
        self.db.flush()

    def delete_brand(self, brand: Brand) -> None:
        self.db.delete(brand)
        self.db.flush()