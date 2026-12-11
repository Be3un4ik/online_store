
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.cart import Cart
from app.models.order import Order, OrderItem
from app.models.payment import Payment
from app.models.delivery import Delivery
from app.repositories.order_repository import OrderRepository


class OrderService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = OrderRepository(db)

    def create_order(
        self,
        customer_id: int,
        delivery_address_id: int,
        payment_method: str
    ) -> Order:
        try:
            # 1. Получаем и блокируем активную корзину.
            cart = self.repository.get_cart_for_update(customer_id)

            if cart is None or not cart.items:
                raise ValueError("Корзина пуста")

            # 2. Проверяем принадлежность адреса покупателю.
            address = self.repository.get_customer_address(
                delivery_address_id,
                customer_id
            )

            if address is None:
                raise ValueError("Указанный адрес не найден")

            # 3. Блокируем все товары в стабильном порядке.
            product_ids = [item.product_id for item in cart.items]

            products = self.repository.get_products_for_update(
                product_ids
            )
            products_by_id = {
                product.product_id: product
                for product in products
            }

            if len(products_by_id) != len(product_ids):
                raise ValueError("Один или несколько товаров не найдены")

            # 4. Проверяем остатки и рассчитываем сумму заказа.
            total = Decimal("0.00")

            for cart_item in cart.items:
                product = products_by_id[cart_item.product_id]

                if not product.is_active:
                    raise ValueError(
                        f"Товар «{product.product_name}» больше недоступен"
                    )

                if product.stock_quantity < cart_item.quantity:
                    raise ValueError(
                        f"Недостаточно товара «{product.product_name}» на складе"
                    )

                total += product.price * cart_item.quantity

            # 5. Создаём заказ.
            order = Order(
                customer_id=customer_id,
                delivery_address_id=delivery_address_id,
                status="new"
            )
            self.db.add(order)
            self.db.flush()

            # 6. Создаём позиции и списываем остатки.
            for cart_item in cart.items:
                product = products_by_id[cart_item.product_id]

                order_item = OrderItem(
                    order_id=order.order_id,
                    product_id=product.product_id,
                    quantity=cart_item.quantity,
                    unit_price=product.price
                )
                self.db.add(order_item)

                product.stock_quantity -= cart_item.quantity

            # 7. Создаём запись об оплате.
            payment = Payment(
                order_id=order.order_id,
                amount=total,
                payment_method=payment_method,
                status="pending"
            )
            self.db.add(payment)

            # 8. Создаём запись о доставке.
            delivery = Delivery(
                order_id=order.order_id,
                delivery_status="pending"
            )
            self.db.add(delivery)

            # 9. Закрываем корзину.
            cart.status = "converted"

            # 10. Фиксируем все изменения одной транзакцией.
            self.db.commit()

            return self.repository.get_order(
                order.order_id,
                customer_id
            )

        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError(
                "Не удалось оформить заказ из-за конфликта данных"
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def get_customer_orders(self, customer_id: int) -> list[Order]:
        return self.repository.get_customer_orders(customer_id)

    def get_customer_order(
        self,
        order_id: int,
        customer_id: int
    ) -> Order:
        order = self.repository.get_order(order_id, customer_id)

        if order is None:
            raise ValueError("Заказ не найден")

        return order
