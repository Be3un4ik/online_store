
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.supply import Supplier, Supply, SupplyItem
from app.models.catalog import Product


class SupplyRepository:
    def __init__(self, db: Session):
        self.db = db

    # ---------- SUPPLIERS ----------

    def get_supplier(self, supplier_id: int) -> Supplier | None:
        return self.db.get(Supplier, supplier_id)

    def get_all_suppliers(self) -> list[Supplier]:
        statement = (
            select(Supplier)
            .order_by(Supplier.supplier_name)
        )
        return list(self.db.scalars(statement).all())

    def create_supplier(self, supplier: Supplier) -> Supplier:
        self.db.add(supplier)
        self.db.flush()
        return supplier

    # ---------- PRODUCTS ----------

    def get_products_for_update(
        self,
        product_ids: list[int]
    ) -> list[Product]:
        statement = (
            select(Product)
            .where(Product.product_id.in_(product_ids))
            .order_by(Product.product_id)
            .with_for_update()
        )
        return list(self.db.scalars(statement).all())

    # ---------- SUPPLIES ----------

    def get_supply(self, supply_id: int) -> Supply | None:
        statement = (
            select(Supply)
            .where(Supply.supply_id == supply_id)
            .options(
                selectinload(Supply.items).selectinload(SupplyItem.product),
                selectinload(Supply.supplier)
            )
        )
        return self.db.scalar(statement)

    def get_supply_for_update(self, supply_id: int) -> Supply | None:
        statement = (
            select(Supply)
            .where(Supply.supply_id == supply_id)
            .options(
                selectinload(Supply.items).selectinload(SupplyItem.product),
                selectinload(Supply.supplier)
            )
            .with_for_update()
        )
        return self.db.scalar(statement)

    def get_all_supplies(self) -> list[Supply]:
        statement = (
            select(Supply)
            .options(
                selectinload(Supply.items).selectinload(SupplyItem.product),
                selectinload(Supply.supplier)
            )
            .order_by(Supply.supply_date.desc())
        )
        return list(self.db.scalars(statement).all())

    def create_supply(self, supply: Supply) -> Supply:
        self.db.add(supply)
        self.db.flush()
        return supply

    def get_product(self, product_id: int) -> Product | None:
        return self.db.get(Product, product_id)
