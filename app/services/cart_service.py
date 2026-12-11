
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.cart import CartItem
from app.repositories.cart_repository import CartRepository


class CartService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = CartRepository(db)

    def get_cart(self, customer_id: int):
        return self.repository.get_active_cart(customer_id)

    def add_item(
        self,
        customer_id: int,
        product_id: int,
        quantity: int
    ):
        try:
            product = self.repository.get_active_product(product_id)

            if product is None:
                raise ValueError("Товар не найден или неактивен")

            cart = self.repository.get_active_cart(customer_id)

            if cart is None:
                cart = self.repository.create_cart(customer_id)

            item = self.repository.get_item(
                cart.cart_id,
                product_id
            )

            new_quantity = quantity

            if item is not None:
                new_quantity += item.quantity

            if new_quantity > product.stock_quantity:
                raise ValueError("Недостаточно товара на складе")

            if item is None:
                item = CartItem(
                    cart_id=cart.cart_id,
                    product_id=product_id,
                    quantity=quantity
                )
                self.repository.add_item(item)
            else:
                item.quantity = new_quantity
                self.db.flush()

            self.db.commit()

            return self.repository.get_active_cart(customer_id)

        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError(
                "Не удалось обновить корзину. Повторите операцию."
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def update_item(
        self,
        customer_id: int,
        product_id: int,
        quantity: int
    ):
        try:
            cart = self.repository.get_active_cart(customer_id)

            if cart is None:
                raise ValueError("Активная корзина не найдена")

            item = self.repository.get_item(
                cart.cart_id,
                product_id
            )

            if item is None:
                raise ValueError("Товар отсутствует в корзине")

            product = self.repository.get_active_product(product_id)

            if product is None:
                raise ValueError("Товар не найден или неактивен")

            if quantity > product.stock_quantity:
                raise ValueError("Недостаточно товара на складе")

            item.quantity = quantity
            self.db.flush()
            self.db.commit()

            return self.repository.get_active_cart(customer_id)

        except Exception:
            self.db.rollback()
            raise

    def remove_item(
        self,
        customer_id: int,
        product_id: int
    ):
        try:
            cart = self.repository.get_active_cart(customer_id)

            if cart is None:
                raise ValueError("Активная корзина не найдена")

            item = self.repository.get_item(
                cart.cart_id,
                product_id
            )

            if item is None:
                raise ValueError("Товар отсутствует в корзине")

            self.repository.delete_item(item)
            self.db.commit()

            return self.repository.get_active_cart(customer_id)

        except Exception:
            self.db.rollback()
            raise
