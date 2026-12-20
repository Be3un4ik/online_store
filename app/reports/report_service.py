
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


class ReportService:
    def __init__(self, db: Session):
        self.db = db

    def _execute(
        self,
        query: str,
        params: dict[str, Any] | None = None
    ) -> list[dict]:
        result = self.db.execute(
            text(query),
            params or {}
        )
        return [dict(row) for row in result.mappings().all()]

    # ---------- 1. SALES BY PRODUCTS ----------

    def sales_by_products(
        self,
        date_from: datetime | None = None,
        date_to: datetime | None = None
    ) -> list[dict]:
        query = """
            SELECT
                p.product_id,
                p.product_name,
                p.sku,
                c.category_name,
                COUNT(DISTINCT o.order_id) AS orders_count,
                SUM(oi.quantity) AS quantity_sold,
                SUM(oi.quantity * oi.unit_price) AS total_revenue,
                AVG(oi.unit_price) AS average_price
            FROM order_items oi
            JOIN orders o ON o.order_id = oi.order_id
            JOIN products p ON p.product_id = oi.product_id
            JOIN categories c ON c.category_id = p.category_id
            JOIN payments pay ON pay.order_id = o.order_id
            WHERE o.status = 'completed'
              AND pay.status = 'paid'
              AND (CAST(:date_from AS TIMESTAMP) IS NULL OR o.order_date >= :date_from)
              AND (CAST(:date_to AS TIMESTAMP) IS NULL OR o.order_date <= :date_to)
            GROUP BY
                p.product_id,
                p.product_name,
                p.sku,
                c.category_name
            HAVING SUM(oi.quantity) > 0
            ORDER BY total_revenue DESC
        """

        return self._execute(
            query,
            {
                "date_from": date_from,
                "date_to": date_to
            }
        )

    # ---------- 2. SALES BY CUSTOMERS ----------

    def sales_by_customers(
        self,
        date_from: datetime | None = None,
        date_to: datetime | None = None
    ) -> list[dict]:
        query = """
            SELECT
                c.customer_id,
                c.first_name,
                c.last_name,
                c.email,
                COUNT(DISTINCT o.order_id) AS orders_count,
                SUM(oi.quantity * oi.unit_price) AS total_spent,
                MAX(o.order_date) AS last_order_date,
                (
                    SELECT COUNT(*)
                    FROM deliveries d
                    WHERE d.order_id IN (
                        SELECT o2.order_id
                        FROM orders o2
                        WHERE o2.customer_id = c.customer_id
                          AND o2.status = 'completed'
                          AND (
                              CAST(:date_from AS TIMESTAMP) IS NULL
                              OR o2.order_date >= :date_from
                          )
                          AND (
                              CAST(:date_to AS TIMESTAMP) IS NULL
                              OR o2.order_date <= :date_to
                          )
                    )
                ) AS deliveries_count
            FROM customers c
            JOIN orders o ON o.customer_id = c.customer_id
            JOIN order_items oi ON oi.order_id = o.order_id
            JOIN payments pay ON pay.order_id = o.order_id
            WHERE o.status = 'completed'
              AND pay.status = 'paid'
              AND (CAST(:date_from AS TIMESTAMP) IS NULL OR o.order_date >= :date_from)
              AND (CAST(:date_to AS TIMESTAMP) IS NULL OR o.order_date <= :date_to)
            GROUP BY
                c.customer_id,
                c.first_name,
                c.last_name,
                c.email
            ORDER BY total_spent DESC
        """

        return self._execute(
            query,
            {
                "date_from": date_from,
                "date_to": date_to
            }
        )

    # ---------- 3. EMPLOYEE PERFORMANCE ----------

    def employee_performance(
        self,
        date_from: datetime | None = None,
        date_to: datetime | None = None
    ) -> list[dict]:
        query = """
            SELECT
                e.employee_id,
                e.first_name,
                e.last_name,
                COUNT(DISTINCT o.order_id) AS processed_orders,
                COUNT(DISTINCT o.customer_id) AS unique_customers,
                COALESCE(
                    SUM(oi.quantity * oi.unit_price),
                    0
                ) AS total_order_amount
            FROM employees e
            LEFT JOIN orders o ON o.employee_id = e.employee_id
                AND o.status = 'completed'
                AND (CAST(:date_from AS TIMESTAMP) IS NULL OR o.order_date >= :date_from)
                AND (CAST(:date_to AS TIMESTAMP) IS NULL OR o.order_date <= :date_to)
            LEFT JOIN order_items oi ON oi.order_id = o.order_id
            GROUP BY
                e.employee_id,
                e.first_name,
                e.last_name
            ORDER BY processed_orders DESC
        """

        return self._execute(
            query,
            {
                "date_from": date_from,
                "date_to": date_to
            }
        )

    # ---------- 4. SUPPLIER PURCHASES ----------

    def supplier_purchases(
        self,
        date_from: datetime | None = None,
        date_to: datetime | None = None
    ) -> list[dict]:
        query = """
            SELECT
                s.supplier_id,
                s.supplier_name,
                COUNT(DISTINCT sp.supply_id) AS supplies_count,
                COUNT(DISTINCT si.product_id) AS products_count,
                SUM(si.quantity) AS total_quantity,
                SUM(si.quantity * si.purchase_price) AS total_cost,
                MAX(sp.supply_date) AS last_supply_date
            FROM suppliers s
            JOIN supplies sp ON sp.supplier_id = s.supplier_id
            JOIN supply_items si ON si.supply_id = sp.supply_id
            JOIN products p ON p.product_id = si.product_id
            WHERE sp.status = 'received'
              AND (CAST(:date_from AS TIMESTAMP) IS NULL OR sp.supply_date >= :date_from)
              AND (CAST(:date_to AS TIMESTAMP) IS NULL OR sp.supply_date <= :date_to)
            GROUP BY
                s.supplier_id,
                s.supplier_name
            HAVING SUM(si.quantity) > 0
            ORDER BY total_cost DESC
        """

        return self._execute(
            query,
            {
                "date_from": date_from,
                "date_to": date_to
            }
        )

    # ---------- 5. INVENTORY ----------

    def inventory_report(self) -> list[dict]:
        query = """
            SELECT
                p.product_id,
                p.sku,
                p.product_name,
                c.category_name,
                b.brand_name,
                p.price,
                p.stock_quantity,
                p.price * p.stock_quantity AS stock_value,
                CASE
                    WHEN p.stock_quantity = 0 THEN 'Нет в наличии'
                    WHEN p.stock_quantity <= 5 THEN 'Критический остаток'
                    WHEN p.stock_quantity <= 20 THEN 'Низкий остаток'
                    ELSE 'Достаточный остаток'
                END AS stock_status
            FROM products p
            JOIN categories c ON c.category_id = p.category_id
            LEFT JOIN brands b ON b.brand_id = p.brand_id
            ORDER BY
                p.stock_quantity ASC,
                p.product_name
        """

        return self._execute(query)
