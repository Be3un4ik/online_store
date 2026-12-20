from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.supply import Supplier, Supply, SupplyItem
from app.repositories.supply_repository import SupplyRepository


class SupplyService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = SupplyRepository(db)

    # ---------- SUPPLIERS ----------

    def get_all_suppliers(self) -> list[Supplier]:
        return self.repository.get_all_suppliers()

    def create_supplier(self, data: dict) -> Supplier:
        try:
            supplier = Supplier(**data)
            self.repository.create_supplier(supplier)
            self.db.commit()
            self.db.refresh(supplier)
            return supplier
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("Не удалось создать поставщика") from exc
        except Exception:
            self.db.rollback()
            raise

    # ---------- SUPPLIES ----------

    def get_all_supplies(self) -> list[Supply]:
        return self.repository.get_all_supplies()

    def get_supply(self, supply_id: int) -> Supply:
        supply = self.repository.get_supply(supply_id)

        if supply is None:
            raise ValueError("Поставка не найдена")

        return supply

    def create_supply(
        self,
        supplier_id: int,
        employee_id: int,
        items_data: list[dict]
    ) -> Supply:
        try:
            supplier = self.repository.get_supplier(supplier_id)

            if supplier is None:
                raise ValueError("Поставщик не найден")

            if not items_data:
                raise ValueError("Поставка должна содержать товары")

            product_ids = [item["product_id"] for item in items_data]

            if len(product_ids) != len(set(product_ids)):
                raise ValueError("Один товар нельзя добавить в поставку дважды")

            products = self.repository.get_products_for_update(product_ids)
            found_ids = {product.product_id for product in products}

            if found_ids != set(product_ids):
                raise ValueError("Один или несколько товаров не найдены")

            supply = Supply(
                supplier_id=supplier_id,
                employee_id=employee_id,
                status="draft"
            )

            for item in items_data:
                supply.items.append(
                    SupplyItem(
                        product_id=item["product_id"],
                        quantity=item["quantity"],
                        purchase_price=item["purchase_price"]
                    )
                )

            self.repository.create_supply(supply)
            self.db.commit()

            return self.get_supply(supply.supply_id)

        except ValueError:
            self.db.rollback()
            raise
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("Ошибка целостности данных при создании поставки") from exc
        except Exception:
            self.db.rollback()
            raise

    def receive_supply(self, supply_id: int) -> Supply:
        try:
            supply = self.repository.get_supply_for_update(supply_id)

            if supply is None:
                raise ValueError("Поставка не найдена")

            if supply.status != "draft":
                raise ValueError("Принимать можно только черновую поставку")

            if not supply.items:
                raise ValueError("Нельзя принять пустую поставку")

            product_ids = [item.product_id for item in supply.items]
            products = self.repository.get_products_for_update(product_ids)

            products_by_id = {
                product.product_id: product
                for product in products
            }

            if len(products_by_id) != len(product_ids):
                raise ValueError("Не все товары поставки существуют")

            for item in supply.items:
                self.db.execute(
                    text("""
                        SELECT increase_product_stock(
                            :product_id,
                            :quantity
                        )
                    """),
                    {
                        "product_id": item.product_id,
                        "quantity": item.quantity
                    }
                )

            supply.status = "received"

            self.db.commit()

            return self.get_supply(supply_id)

        except ValueError:
            self.db.rollback()
            raise
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("Ошибка при обновлении складских остатков") from exc
        except Exception:
            self.db.rollback()
            raise

    def cancel_supply(self, supply_id: int) -> Supply:
        try:
            supply = self.repository.get_supply_for_update(supply_id)

            if supply is None:
                raise ValueError("Поставка не найдена")

            if supply.status != "draft":
                raise ValueError("Отменить можно только черновую поставку")

            supply.status = "cancelled"

            self.db.commit()

            return self.get_supply(supply_id)

        except ValueError:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise
