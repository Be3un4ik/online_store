
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.cart import Cart, CartItem
from app.models.catalog import Product


class CartRepository:
    def __init__(self, db: Session):
        self.db = db

    # Получение активного товара.
    def get_active_product(
        self,
        product_id: int,
        for_update: bool = False
    ) -> Product | None:
        statement = select(Product).where(
            Product.product_id == product_id,
            Product.is_active.is_(True)
        )

        if for_update:
            statement = statement.with_for_update()

        return self.db.scalar(statement)

    # Получение активной корзины покупателя.
    def get_active_cart(
        self,
        customer_id: int,
        for_update: bool = False
    ) -> Cart | None:
        statement = (
            select(Cart)
            .where(
                Cart.customer_id == customer_id,
                Cart.status == "active"
            )
            .options(
                selectinload(Cart.items)
                .selectinload(CartItem.product)
            )
        )

        if for_update:
            statement = statement.with_for_update()

        return self.db.scalar(statement)

    # Получение позиции корзины.
    def get_item(
        self,
        cart_id: int,
        product_id: int
    ) -> CartItem | None:
        statement = select(CartItem).where(
            CartItem.cart_id == cart_id,
            CartItem.product_id == product_id
        )

        return self.db.scalar(statement)

    # Создание корзины.
    def create_cart(self, customer_id: int) -> Cart:
        cart = Cart(
            customer_id=customer_id,
            status="active"
        )

        self.db.add(cart)
        self.db.flush()

        return cart

    # Добавление позиции в корзину.
    def add_item(self, item: CartItem) -> CartItem:
        self.db.add(item)
        self.db.flush()

        return item

    # Удаление позиции из корзины.
    def delete_item(self, item: CartItem) -> None:
        self.db.delete(item)
        self.db.flush()
