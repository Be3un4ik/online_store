
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.catalog import Category, Brand, Product
from app.repositories.catalog_repository import CatalogRepository


class CatalogService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = CatalogRepository(db)

    # ---------- CATEGORY ----------

    def create_category(self, data: dict) -> Category:
        category = Category(**data)

        try:
            self.repository.create_category(category)
            self.db.commit()
            self.db.refresh(category)
            return category
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Категория с таким названием уже существует")

    def update_category(
        self,
        category_id: int,
        data: dict
    ) -> Category:
        category = self.repository.get_category(category_id)

        if category is None:
            raise ValueError("Категория не найдена")

        for key, value in data.items():
            if value is not None:
                setattr(category, key, value)

        try:
            self.repository.update_category(category)
            self.db.commit()
            self.db.refresh(category)
            return category
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Категория с таким названием уже существует")

    def delete_category(self, category_id: int) -> None:
        category = self.repository.get_category(category_id)

        if category is None:
            raise ValueError("Категория не найдена")

        try:
            self.repository.delete_category(category)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ValueError(
                "Нельзя удалить категорию, к которой привязаны товары"
            )

    # ---------- BRAND ----------

    def create_brand(self, data: dict) -> Brand:
        brand = Brand(**data)

        try:
            self.repository.create_brand(brand)
            self.db.commit()
            self.db.refresh(brand)
            return brand
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Бренд с таким названием уже существует")

    def update_brand(
        self,
        brand_id: int,
        data: dict
    ) -> Brand:
        brand = self.repository.get_brand(brand_id)

        if brand is None:
            raise ValueError("Бренд не найден")

        for key, value in data.items():
            if value is not None:
                setattr(brand, key, value)

        try:
            self.repository.update_brand(brand)
            self.db.commit()
            self.db.refresh(brand)
            return brand
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Бренд с таким названием уже существует")

    def delete_brand(self, brand_id: int) -> None:
        brand = self.repository.get_brand(brand_id)

        if brand is None:
            raise ValueError("Бренд не найден")

        try:
            self.repository.delete_brand(brand)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Не удалось удалить бренд")

    # ---------- PRODUCT ----------

    def get_products(
            self,
            search: str | None = None,
            category_id: int | None = None,
            brand_id: int | None = None,
            min_price: Decimal | None = None,
            max_price: Decimal | None = None,
            sort_by: str = "name",
            descending: bool = False,
            page: int = 1,
            page_size: int = 20
    ) -> list[Product]:

        if page < 1:
            raise ValueError("Номер страницы должен быть больше нуля")

        if page_size < 1 or page_size > 100:
            raise ValueError("Размер страницы должен быть от 1 до 100")

        if min_price is not None and min_price < 0:
            raise ValueError("Минимальная цена не может быть отрицательной")

        if max_price is not None and max_price < 0:
            raise ValueError("Максимальная цена не может быть отрицательной")

        if (
                min_price is not None
                and max_price is not None
                and min_price > max_price
        ):
            raise ValueError("Минимальная цена не может быть выше максимальной")

        if sort_by not in {"name", "price", "stock"}:
            raise ValueError("Недопустимое поле сортировки")

        offset = (page - 1) * page_size

        return self.repository.get_products(
            active_only=True,
            search=search,
            category_id=category_id,
            brand_id=brand_id,
            min_price=min_price,
            max_price=max_price,
            sort_by=sort_by,
            descending=descending,
            offset=offset,
            limit=page_size
        )

    def create_product(self, data: dict) -> Product:
        category = self.repository.get_category(data["category_id"])

        if category is None:
            raise ValueError("Указанная категория не существует")

        brand_id = data.get("brand_id")

        if brand_id is not None:
            brand = self.repository.get_brand(brand_id)

            if brand is None:
                raise ValueError("Указанный бренд не существует")

        product = Product(**data)

        try:
            self.repository.create_product(product)
            self.db.commit()
            self.db.refresh(product)
            return product
        except IntegrityError:
            self.db.rollback()
            raise ValueError(
                "Не удалось создать товар. Возможно, такой SKU уже существует"
            )

    def update_product(
        self,
        product_id: int,
        data: dict
    ) -> Product:
        product = self.repository.get_product(product_id)

        if product is None:
            raise ValueError("Товар не найден")

        category_id = data.get("category_id")

        if category_id is not None:
            if self.repository.get_category(category_id) is None:
                raise ValueError("Указанная категория не существует")

        if "brand_id" in data and data["brand_id"] is not None:
            if self.repository.get_brand(data["brand_id"]) is None:
                raise ValueError("Указанный бренд не существует")

        for key, value in data.items():
            if value is not None:
                setattr(product, key, value)

        try:
            self.repository.update_product(product)
            self.db.commit()
            self.db.refresh(product)
            return product
        except IntegrityError:
            self.db.rollback()
            raise ValueError(
                "Не удалось обновить товар. Возможно, такой SKU уже существует"
            )

    def deactivate_product(self, product_id: int) -> Product:
        product = self.repository.get_product(product_id)

        if product is None:
            raise ValueError("Товар не найден")

        product = self.repository.deactivate_product(product)
        self.db.commit()
        self.db.refresh(product)

        return product
