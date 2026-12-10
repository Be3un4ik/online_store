from pathlib import Path
from app.db.session import SessionLocal
from app.models import Role

from scripts.seed_data import (
    generate_roles,
    generate_customers,
    generate_employees,
    generate_addresses,
    generate_user_accounts,
    generate_categories,
    generate_brands,
    generate_products,
    generate_carts,
    generate_cart_items,
    generate_orders,
    generate_order_items,
    generate_payments,
    generate_deliveries,
    generate_suppliers,
    generate_supplies,
    generate_reviews
)


def seed_database():
    credentials = []

    with SessionLocal() as session:
        try:
            with session.begin():
                # Защита от случайного повторного заполнения
                if session.query(Role).first() is not None:
                    raise RuntimeError(
                        "База уже содержит роли. "
                        "Очистите тестовые данные перед повторной генерацией."
                    )

                print("Создание ролей...")
                roles = generate_roles(session)

                print("Создание покупателей...")
                customers = generate_customers(session, count=1000)

                print("Создание сотрудников...")
                employees = generate_employees(session, count=10)

                print("Создание адресов...")
                addresses = generate_addresses(session, customers)

                print("Создание учётных записей...")
                credentials = generate_user_accounts(
                    session,
                    roles,
                    customers,
                    employees,
                )

                print("Создание категорий...")
                categories = generate_categories(session)

                print("Создание брендов...")
                brands = generate_brands(session)

                print("Создание товаров...")
                products = generate_products(
                    session,
                    categories,
                    brands,
                    count=1000,
                )
                print("Создание корзин...")
                carts = generate_carts(session, customers)

                print("Создание позиций корзин...")
                cart_items = generate_cart_items(
                    session,
                    carts,
                    products,
                )
                print("Создание заказов...")
                orders = generate_orders(
                    session,
                    customers,
                    employees,
                    addresses,
                    count=1000,
                )

                print("Создание позиций заказов...")
                order_items = generate_order_items(
                    session,
                    orders,
                    products,
                )
                print("Создание оплат...")
                payments = generate_payments(
                    session,
                    orders,
                    order_items,
                )

                print("Создание доставок...")
                deliveries = generate_deliveries(
                    session,
                    orders,
                )

                print("Создание поставщиков...")
                suppliers = generate_suppliers(session, count=20)

                print("Создание поставок...")
                supplies, supply_items = generate_supplies(
                    session,
                    suppliers,
                    employees,
                    products,
                    count=1000,
                )
                print("Создание отзывов...")
                reviews = generate_reviews(
                    session,
                    orders,
                    order_items,
                )

            print("\nБазовые данные успешно созданы.")

        except Exception:
            print("Ошибка генерации. Изменения отменены.")
            raise

    # Сохраняем учётные данные после успешного commit
    credentials_file = Path("credentials.txt")

    with credentials_file.open("w", encoding="utf-8") as file:
        for account in credentials:
            file.write(
                f"Логин: {account['login']} | "
                f"Пароль: {account['password']} | "
                f"Роль: {account['role']}\n"
            )

    print(f"\nУчётные данные сохранены в {credentials_file}")

if __name__ == "__main__":
    seed_database()
