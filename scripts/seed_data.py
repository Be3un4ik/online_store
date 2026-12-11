from datetime import timedelta, timezone
import random
import secrets
from decimal import Decimal

from faker import Faker

from app.core.security import hash_password


fake = Faker("ru_RU")


def generate_roles(session):
    """Создаёт три системные роли."""
    from app.models import Role

    roles = [
        Role(role_name="admin", description="Администратор системы"),
        Role(role_name="manager", description="Менеджер интернет-магазина"),
        Role(role_name="customer", description="Покупатель"),
    ]

    session.add_all(roles)
    session.flush()

    return {role.role_name: role for role in roles}


def generate_customers(session, count=100):
    """Создаёт покупателей."""
    from app.models import Customer

    customers = []

    for _ in range(count):
        customer = Customer(
            first_name=fake.first_name(),
            last_name=fake.last_name(),
            phone=fake.unique.phone_number()[:30],
            email=fake.unique.email(),
        )
        customers.append(customer)

    session.add_all(customers)
    session.flush()

    return customers


def generate_employees(session, count=10):
    """Создаёт сотрудников."""
    from app.models import Employee

    employees = []

    for _ in range(count):
        employee = Employee(
            first_name=fake.first_name(),
            last_name=fake.last_name(),
            phone=fake.unique.phone_number()[:30],
            email=fake.unique.email(),
        )
        employees.append(employee)

    session.add_all(employees)
    session.flush()

    return employees


def generate_addresses(session, customers, addresses_per_customer=2):
    """Создаёт адреса для покупателей."""
    from app.models import Address

    addresses = []

    for customer in customers:
        for _ in range(addresses_per_customer):
            address = Address(
                customer_id=customer.customer_id,
                country="Россия",
                city=fake.city(),
                street=fake.street_name(),
                house=fake.building_number(),
                apartment=(
                    fake.building_number()
                    if fake.boolean(chance_of_getting_true=60)
                    else None
                ),
                postal_code=fake.postcode(),
            )
            addresses.append(address)

    session.add_all(addresses)
    session.flush()

    return addresses


def generate_user_accounts(session, roles, customers, employees):
    """Создаёт учётные записи администратора, менеджеров и покупателей."""
    from app.models import UserAccount

    accounts = []
    credentials = []

    # Учётная запись администратора
    admin_password = secrets.token_urlsafe(12)

    admin = UserAccount(
        role_id=roles["admin"].role_id,
        login="admin",
        password_hash=hash_password(admin_password),
        is_blocked=False,
    )

    accounts.append(admin)
    credentials.append({
        "login": "admin",
        "password": admin_password,
        "role": "admin",
    })

    # Учётные записи менеджеров
    for employee in employees:
        password = secrets.token_urlsafe(12)
        login = f"manager_{employee.employee_id}"

        account = UserAccount(
            role_id=roles["manager"].role_id,
            employee_id=employee.employee_id,
            login=login,
            password_hash=hash_password(password),
            is_blocked=False,
        )

        accounts.append(account)
        credentials.append({
            "login": login,
            "password": password,
            "role": "manager",
        })

    # Учётные записи покупателей
    for customer in customers:
        password = secrets.token_urlsafe(12)
        login = f"customer_{customer.customer_id}"

        account = UserAccount(
            role_id=roles["customer"].role_id,
            customer_id=customer.customer_id,
            login=login,
            password_hash=hash_password(password),
            is_blocked=False,
        )

        accounts.append(account)
        credentials.append({
            "login": login,
            "password": password,
            "role": "customer",
        })

    session.add_all(accounts)
    session.flush()

    return credentials


def generate_categories(session):
    """Создаёт категории товаров."""
    from app.models import Category

    category_names = [
        "Электроника",
        "Бытовая техника",
        "Одежда",
        "Обувь",
        "Мебель",
        "Спорт и отдых",
        "Красота и здоровье",
        "Автотовары",
        "Книги",
        "Товары для дома",
        "Детские товары",
        "Аксессуары",
        "Компьютерная техника",
        "Сад и огород",
        "Товары для животных",
    ]

    categories = [
        Category(
            category_name=name,
            description=f"Товары категории «{name}»",
        )
        for name in category_names
    ]

    session.add_all(categories)
    session.flush()

    return categories


def generate_brands(session):
    """Создаёт бренды товаров."""
    from app.models import Brand

    brand_names = [
        "Samsung", "Apple", "Xiaomi", "Sony", "LG",
        "Philips", "Bosch", "HP", "Lenovo", "Asus",
        "Acer", "Dell", "Panasonic", "Haier", "Huawei",
        "Canon", "JBL", "Puma", "Adidas", "Nike",
    ]

    brands = [
        Brand(
            brand_name=name,
            description=f"Бренд {name}",
        )
        for name in brand_names
    ]

    session.add_all(brands)
    session.flush()

    return brands


def generate_products(session, categories, brands, count=1000):
    """Создаёт товары интернет-магазина."""
    from app.models import Product

    products = []

    for _ in range(count):
        product = Product(
            category_id=random.choice(categories).category_id,
            brand_id=random.choice(brands).brand_id,
            sku=fake.unique.bothify(text="SKU-########"),
            product_name=fake.catch_phrase(),
            description=fake.text(max_nb_chars=200),
            price=Decimal(random.randint(5000, 10000000)) / 100,
            stock_quantity=random.randint(0, 500),
            is_active=True,
        )

        products.append(product)

    session.add_all(products)
    session.flush()

    return products

def generate_carts(session, customers):
    """Создаёт активные корзины покупателей."""
    from app.models import Cart

    carts = []

    for customer in customers:
        cart = Cart(
            customer_id=customer.customer_id,
            status="active",
        )
        carts.append(cart)

    session.add_all(carts)
    session.flush()

    return carts


def generate_cart_items(session, carts, products):
    """Добавляет товары в корзины."""
    from app.models import CartItem

    cart_items = []

    for cart in carts:
        # В каждой корзине от 2 до 8 разных товаров
        selected_products = random.sample(
            products,
            k=random.randint(2, 8),
        )

        for product in selected_products:
            item = CartItem(
                cart_id=cart.cart_id,
                product_id=product.product_id,
                quantity=random.randint(1, 5),
            )
            cart_items.append(item)

    session.add_all(cart_items)
    session.flush()

    return cart_items



def generate_orders(session, customers, employees, addresses, count=5000):
    """Создаёт заказы покупателей."""
    from app.models import Order

    orders = []

    for _ in range(count):
        customer = random.choice(customers)

        # Выбираем адрес именно этого покупателя
        customer_addresses = [
            address
            for address in addresses
            if address.customer_id == customer.customer_id
        ]

        order = Order(
            customer_id=customer.customer_id,
            employee_id=random.choice(employees).employee_id,
            delivery_address_id=random.choice(customer_addresses).address_id,
            order_date=fake.date_time_between(
                start_date="-1y",
                end_date="-14d",
                tzinfo=timezone.utc,
            ),
            status=random.choices(
                [
                    "new",
                    "confirmed",
                    "processing",
                    "shipped",
                    "completed",
                    "cancelled",
                ],
                weights=[10, 10, 10, 10, 40, 20],
                k=1,
            )[0],
        )

        orders.append(order)

    session.add_all(orders)
    session.flush()

    return orders


def generate_order_items(session, orders, products):
    """Создаёт позиции заказов с сохранением цены на момент покупки."""
    from app.models import OrderItem

    order_items = []

    for order in orders:
        selected_products = random.sample(
            products,
            k=random.randint(1, 5),
        )

        for product in selected_products:
            item = OrderItem(
                order_id=order.order_id,
                product_id=product.product_id,
                quantity=random.randint(1, 4),
                unit_price=product.price,
            )

            order_items.append(item)

    session.add_all(order_items)
    session.flush()

    return order_items

def generate_payments(session, orders, order_items):
    """Создаёт оплаты для заказов."""
    from app.models import Payment

    items_by_order = {}

    for item in order_items:
        items_by_order.setdefault(item.order_id, []).append(item)

    payments = []

    for order in orders:
        amount = sum(
            (
                item.unit_price * item.quantity
                for item in items_by_order[order.order_id]
            ),
            Decimal("0.00"),
        )

        payment_status = (
            "pending" if order.status == "new"
            else "failed" if order.status == "cancelled"
            else "paid"
        )

        payment = Payment(
            order_id=order.order_id,
            payment_date=(
                order.order_date + timedelta(hours=random.randint(1, 72))
                if payment_status != "pending"
                else None
            ),
            amount=amount,
            payment_method=random.choice([
                "card",
                "cash",
                "bank_transfer",
            ]),
            status=payment_status,
        )

        payments.append(payment)

    session.add_all(payments)
    session.flush()

    return payments


def generate_deliveries(session, orders):
    """Создаёт доставки для заказов."""
    from app.models import Delivery

    deliveries = []

    for order in orders:
        if order.status == "completed":
            delivery_status = "delivered"
        elif order.status == "shipped":
            delivery_status = "in_transit"
        elif order.status == "cancelled":
            delivery_status = "cancelled"
        else:
            delivery_status = "pending"

        is_delivered_or_shipped = delivery_status in (
            "delivered",
            "in_transit",
        )

        delivery = Delivery(
            order_id=order.order_id,
            delivery_date=(
                order.order_date + timedelta(days=random.randint(1, 14))
                if is_delivered_or_shipped
                else None
            ),
            delivery_status=delivery_status,
            tracking_number=(
                fake.unique.bothify(text="TRK-##########")
                if is_delivered_or_shipped
                else None
            ),
        )

        deliveries.append(delivery)

    session.add_all(deliveries)
    session.flush()

    return deliveries

def generate_suppliers(session, count=20):
    """Создаёт поставщиков."""
    from app.models import Supplier

    suppliers = []

    for _ in range(count):
        supplier = Supplier(
            supplier_name=fake.unique.company(),
            phone=fake.unique.phone_number()[:30],
            email=fake.unique.email(),
            address=fake.address()[:500],
        )
        suppliers.append(supplier)

    session.add_all(suppliers)
    session.flush()

    return suppliers


def generate_supplies(
    session,
    suppliers,
    employees,
    products,
    count=1000,
):
    """Создаёт поставки и их товарные позиции."""
    from app.models import Supply, SupplyItem

    supplies = []
    supply_items = []

    for _ in range(count):
        status = random.choices(
            ["received", "draft", "cancelled"],
            weights=[65, 25, 10],
            k=1,
        )[0]

        supply = Supply(
            supplier_id=random.choice(suppliers).supplier_id,
            employee_id=random.choice(employees).employee_id,
            supply_date=fake.date_time_between(
                start_date="-1y",
                end_date="now",
                tzinfo=timezone.utc,
            ),
            status=status,
        )

        supplies.append(supply)

    session.add_all(supplies)
    session.flush()

    for supply in supplies:
        selected_products = random.sample(
            products,
            k=random.randint(1, 5),
        )

        for product in selected_products:
            quantity = random.randint(5, 100)

            supply_item = SupplyItem(
                supply_id=supply.supply_id,
                product_id=product.product_id,
                quantity=quantity,
                purchase_price=(
                    product.price * Decimal(random.randint(50, 85)) / 100
                ).quantize(Decimal("0.01")),
            )

            supply_items.append(supply_item)

            # При принятой поставке увеличиваем остаток товара.
            if supply.status == "received":
                product.stock_quantity += quantity

    session.add_all(supply_items)
    session.flush()

    return supplies, supply_items


def generate_reviews(session, orders, order_items):
    """Создаёт отзывы на товары из завершённых заказов."""
    from app.models import Review

    items_by_order = {}

    for item in order_items:
        items_by_order.setdefault(item.order_id, []).append(item)

    completed_purchases = set()

    for order in orders:
        if order.status != "completed":
            continue

        for item in items_by_order.get(order.order_id, []):
            completed_purchases.add(
                (order.customer_id, item.product_id)
            )

    if len(completed_purchases) < 1000:
        raise RuntimeError(
            "Недостаточно завершённых покупок для создания "
            "1000 уникальных отзывов."
        )

    selected_purchases = random.sample(
        list(completed_purchases),
        k=1000,
    )

    reviews = []

    for customer_id, product_id in selected_purchases:
        review = Review(
            customer_id=customer_id,
            product_id=product_id,
            rating=random.choices(
                [1, 2, 3, 4, 5],
                weights=[2, 4, 8, 25, 61],
                k=1,
            )[0],
            comment=fake.paragraph(nb_sentences=2),
        )

        reviews.append(review)

    session.add_all(reviews)
    session.flush()

    return reviews