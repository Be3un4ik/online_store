
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.cart import Cart, CartItem
from app.models.catalog import Product
from app.models.address import Address
from app.models.order import Order, OrderItem


class OrderRepository:
    def __init__(self, db: Session):
        self.db = db

    # Получение активной корзины с блокировкой.
    def get_cart_for_update(
        self,
        customer_id: int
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
            .with_for_update()
        )

        return self.db.scalar(statement)

    # Проверка принадлежности адреса покупателю.
    def get_customer_address(
        self,
        address_id: int,
        customer_id: int
    ) -> Address | None:
        statement = select(Address).where(
            Address.address_id == address_id,
            Address.customer_id == customer_id
        )

        return self.db.scalar(statement)

    # Получение товаров с блокировкой.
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

    # Получение заказа покупателем.
    def get_order(
        self,
        order_id: int,
        customer_id: int
    ) -> Order | None:
        statement = (
            select(Order)
            .where(
                Order.order_id == order_id,
                Order.customer_id == customer_id
            )
            .options(
                selectinload(Order.items)
                .selectinload(OrderItem.product),
                selectinload(Order.payment),
                selectinload(Order.delivery)
            )
        )

        return self.db.scalar(statement)

    # Получение списка заказов покупателя.
    def get_customer_orders(
        self,
        customer_id: int
    ) -> list[Order]:
        statement = (
            select(Order)
            .where(Order.customer_id == customer_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.payment),
                selectinload(Order.delivery)
            )
            .order_by(Order.order_date.desc())
        )

        return list(self.db.scalars(statement).all())

    # Получение всех заказов для менеджера.
    def get_all_orders(self) -> list[Order]:
        statement = (
            select(Order)
            .options(
                selectinload(Order.items),
                selectinload(Order.payment),
                selectinload(Order.delivery)
            )
            .order_by(Order.order_date.desc())
        )

        return list(self.db.scalars(statement).all())

    # Получение заказа с блокировкой для изменения.
    def get_order_for_update(
        self,
        order_id: int
    ) -> Order | None:
        statement = (
            select(Order)
            .where(Order.order_id == order_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.payment),
                selectinload(Order.delivery)
            )
            .with_for_update()
        )

        return self.db.scalar(statement)

    def get_order_by_id(self, order_id: int) -> Order | None:
        statement = (
            select(Order)
            .where(Order.order_id == order_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.payment),
                selectinload(Order.delivery)
            )
        )

        return self.db.scalar(statement)