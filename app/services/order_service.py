
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.order import Order, OrderItem
from app.models.payment import Payment
from app.models.delivery import Delivery
from app.repositories.order_repository import OrderRepository


class OrderService:
    ORDER_TRANSITIONS = {
        "new": {"confirmed", "cancelled"},
        "confirmed": {"processing", "cancelled"},
        "processing": {"shipped"},
        "shipped": {"completed"},
        "completed": set(),
        "cancelled": set()
    }

    PAYMENT_TRANSITIONS = {
        "pending": {"paid", "failed"},
        "paid": {"refunded"},
        "failed": set(),
        "refunded": set()
    }

    DELIVERY_TRANSITIONS = {
        "pending": {"shipped"},
        "shipped": {"in_transit"},
        "in_transit": {"delivered"},
        "delivered": set(),
        "cancelled": set()
    }

    def __init__(self, db: Session):
        self.db = db
        self.repository = OrderRepository(db)

    # Оформление заказа покупателем.

    def create_order(
        self,
        customer_id: int,
        delivery_address_id: int,
        payment_method: str
    ) -> Order:
        try:
            cart = self.repository.get_cart_for_update(customer_id)

            if cart is None or not cart.items:
                raise ValueError("Корзина пуста")

            address = self.repository.get_customer_address(
                delivery_address_id,
                customer_id
            )

            if address is None:
                raise ValueError("Указанный адрес не найден")

            product_ids = [
                item.product_id
                for item in cart.items
            ]

            products = self.repository.get_products_for_update(
                product_ids
            )

            products_by_id = {
                product.product_id: product
                for product in products
            }

            if len(products_by_id) != len(product_ids):
                raise ValueError(
                    "Один или несколько товаров не найдены"
                )

            total = Decimal("0.00")

            for cart_item in cart.items:
                product = products_by_id[cart_item.product_id]

                if not product.is_active:
                    raise ValueError(
                        f"Товар «{product.product_name}» "
                        f"больше недоступен"
                    )

                if product.stock_quantity < cart_item.quantity:
                    raise ValueError(
                        f"Недостаточно товара "
                        f"«{product.product_name}» на складе"
                    )

                total += product.price * cart_item.quantity

            order = Order(
                customer_id=customer_id,
                delivery_address_id=delivery_address_id,
                status="new"
            )

            self.db.add(order)
            self.db.flush()

            for cart_item in cart.items:
                product = products_by_id[cart_item.product_id]

                self.db.add(
                    OrderItem(
                        order_id=order.order_id,
                        product_id=product.product_id,
                        quantity=cart_item.quantity,
                        unit_price=product.price
                    )
                )

            self.db.add(
                Delivery(
                    order_id=order.order_id,
                    delivery_status="pending"
                )
            )

            self.db.add(
                Payment(
                    order_id=order.order_id,
                    amount=total,
                    payment_method=payment_method,
                    status="pending"
                )
            )

            cart.status = "converted"

            self.db.commit()

            return self.repository.get_order(
                order.order_id,
                customer_id
            )

        except IntegrityError as exc:
            self.db.rollback()

            raise ValueError(
                "Не удалось создать заказ из-за нарушения "
                "ограничений базы данных"
            ) from exc

        except Exception:
            self.db.rollback()
            raise

    # Операции покупателя.

    def get_customer_orders(
        self,
        customer_id: int
    ) -> list[Order]:
        return self.repository.get_customer_orders(customer_id)

    def get_customer_order(
        self,
        order_id: int,
        customer_id: int
    ) -> Order:
        order = self.repository.get_order(
            order_id,
            customer_id
        )

        if order is None:
            raise ValueError("Заказ не найден")

        return order

    # Операции менеджера.

    def get_all_orders(self) -> list[Order]:
        return self.repository.get_all_orders()

    def get_manager_order(self, order_id: int) -> Order:
        order = self.repository.get_order_by_id(order_id)

        if order is None:
            raise ValueError("Заказ не найден")

        return order

    def _get_locked_order(self, order_id: int) -> Order:
        order = self.repository.get_order_for_update(order_id)

        if order is None:
            raise ValueError("Заказ не найден")

        return order

    # Обновление статуса заказа.

    def update_order_status(
        self,
        order_id: int,
        new_status: str,
        employee_id: int | None
    ) -> Order:
        try:
            order = self._get_locked_order(order_id)

            allowed = self.ORDER_TRANSITIONS.get(
                order.status,
                set()
            )

            if new_status not in allowed:
                raise ValueError(
                    f"Недопустимый переход заказа: "
                    f"{order.status} → {new_status}"
                )

            if new_status == "shipped":
                if (
                    order.payment is None
                    or order.payment.status != "paid"
                ):
                    raise ValueError(
                        "Нельзя отправить заказ "
                        "до подтверждения оплаты"
                    )

                if (
                    order.delivery is None
                    or order.delivery.delivery_status != "shipped"
                ):
                    raise ValueError(
                        "Сначала необходимо оформить отправку доставки"
                    )

            if new_status == "completed":
                if (
                    order.delivery is None
                    or order.delivery.delivery_status != "delivered"
                ):
                    raise ValueError(
                        "Нельзя завершить заказ "
                        "до подтверждения доставки"
                    )

            if new_status == "cancelled":
                if (
                    order.payment is not None
                    and order.payment.status == "paid"
                ):
                    raise ValueError(
                        "Сначала необходимо оформить возврат оплаты"
                    )

                if (
                    order.payment is not None
                    and order.payment.status not in {
                        "pending",
                        "failed",
                        "refunded"
                    }
                ):
                    raise ValueError(
                        "Невозможно отменить заказ"
                    )

                if (
                    order.delivery is not None
                    and order.delivery.delivery_status != "pending"
                ):
                    raise ValueError(
                        "Нельзя отменить заказ после отправки доставки"
                    )

                if order.delivery is not None:
                    order.delivery.delivery_status = "cancelled"

            order.status = new_status
            order.employee_id = employee_id

            self.db.commit()
            self.db.refresh(order)

            return order

        except Exception:
            self.db.rollback()
            raise

    # Обновление статуса оплаты.

    def update_payment_status(
        self,
        order_id: int,
        new_status: str,
        employee_id: int | None
    ) -> Order:
        try:
            order = self._get_locked_order(order_id)

            if order.payment is None:
                raise ValueError(
                    "Для заказа не найдена оплата"
                )

            current_status = order.payment.status

            allowed = self.PAYMENT_TRANSITIONS.get(
                current_status,
                set()
            )

            if new_status not in allowed:
                raise ValueError(
                    f"Недопустимый переход оплаты: "
                    f"{current_status} → {new_status}"
                )

            if order.status in {"completed", "cancelled"}:
                raise ValueError(
                    "Нельзя изменить оплату завершённого "
                    "или отменённого заказа"
                )

            order.payment.status = new_status

            if new_status == "paid":
                order.payment.payment_date = datetime.now(
                    timezone.utc
                )

            order.employee_id = employee_id

            self.db.commit()
            self.db.refresh(order)

            return order

        except Exception:
            self.db.rollback()
            raise

    # Обновление статуса доставки.

    def update_delivery_status(
        self,
        order_id: int,
        new_status: str,
        employee_id: int | None,
        tracking_number: str | None = None
    ) -> Order:
        try:
            order = self._get_locked_order(order_id)

            if order.delivery is None:
                raise ValueError(
                    "Для заказа не найдена доставка"
                )

            current_status = order.delivery.delivery_status

            allowed = self.DELIVERY_TRANSITIONS.get(
                current_status,
                set()
            )

            if new_status not in allowed:
                raise ValueError(
                    f"Недопустимый переход доставки: "
                    f"{current_status} → {new_status}"
                )

            if order.status in {"completed", "cancelled"}:
                raise ValueError(
                    "Нельзя изменить доставку завершённого "
                    "или отменённого заказа"
                )

            if new_status == "shipped":
                if order.status != "processing":
                    raise ValueError(
                        "Отправить можно только заказ в обработке"
                    )

                if (
                    order.payment is None
                    or order.payment.status != "paid"
                ):
                    raise ValueError(
                        "Перед отправкой необходимо подтвердить оплату"
                    )

                order.delivery.delivery_date = datetime.now(
                    timezone.utc
                )

            if new_status == "in_transit":
                if order.status != "shipped":
                    raise ValueError(
                        "Перед началом доставки заказ "
                        "должен иметь статус «shipped»"
                    )

            if new_status == "delivered":
                if order.status != "shipped":
                    raise ValueError(
                        "Доставить можно только отправленный заказ"
                    )

            if tracking_number is not None:
                order.delivery.tracking_number = tracking_number

            order.delivery.delivery_status = new_status
            order.employee_id = employee_id

            self.db.commit()
            self.db.refresh(order)

            return order

        except IntegrityError as exc:
            self.db.rollback()

            raise ValueError(
                "Такой номер отслеживания уже используется"
            ) from exc

        except Exception:
            self.db.rollback()
            raise
