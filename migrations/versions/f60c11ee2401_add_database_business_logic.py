
from alembic import op


revision = "f60c11ee2401"
down_revision = '3b9d97d1219f'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Функция списания товара со склада.
    op.execute("""
        CREATE OR REPLACE FUNCTION decrease_product_stock(
            p_product_id INTEGER,
            p_quantity INTEGER
        )
        RETURNS VOID
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF p_quantity <= 0 THEN
                RAISE EXCEPTION 'Quantity must be positive';
            END IF;

            UPDATE products
            SET stock_quantity = stock_quantity - p_quantity
            WHERE product_id = p_product_id
              AND stock_quantity >= p_quantity;

            IF NOT FOUND THEN
                RAISE EXCEPTION
                    'Product % does not exist or has insufficient stock',
                    p_product_id;
            END IF;
        END;
        $$;
    """)

    # 2. Функция увеличения остатков при поступлении поставки.
    op.execute("""
        CREATE OR REPLACE FUNCTION increase_product_stock(
            p_product_id INTEGER,
            p_quantity INTEGER
        )
        RETURNS VOID
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF p_quantity <= 0 THEN
                RAISE EXCEPTION 'Quantity must be positive';
            END IF;

            UPDATE products
            SET stock_quantity = stock_quantity + p_quantity
            WHERE product_id = p_product_id;

            IF NOT FOUND THEN
                RAISE EXCEPTION 'Product % not found', p_product_id;
            END IF;
        END;
        $$;
    """)

    # 3. Функция восстановления остатков при отмене заказа.
    op.execute("""
        CREATE OR REPLACE FUNCTION restore_order_stock(
            p_order_id INTEGER
        )
        RETURNS VOID
        LANGUAGE plpgsql
        AS $$
        DECLARE
            item RECORD;
        BEGIN
            FOR item IN
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = p_order_id
            LOOP
                UPDATE products
                SET stock_quantity = stock_quantity + item.quantity
                WHERE product_id = item.product_id;
            END LOOP;
        END;
        $$;
    """)

    # Служебная функция триггера списания.
    op.execute("""
        CREATE OR REPLACE FUNCTION trg_decrease_stock_on_order_item()
        RETURNS TRIGGER
        LANGUAGE plpgsql
        AS $$
        BEGIN
            PERFORM decrease_product_stock(
                NEW.product_id,
                NEW.quantity
            );

            RETURN NEW;
        END;
        $$;
    """)

    # Триггер 1: списание при добавлении позиции заказа.
    op.execute("""
        CREATE TRIGGER order_item_stock_trigger
        AFTER INSERT ON order_items
        FOR EACH ROW
        EXECUTE FUNCTION trg_decrease_stock_on_order_item();
    """)

    # Служебная функция триггера отмены заказа.
    op.execute("""
        CREATE OR REPLACE FUNCTION trg_restore_stock_on_cancel()
        RETURNS TRIGGER
        LANGUAGE plpgsql
        AS $$
        DECLARE
            payment_status_value VARCHAR;
            delivery_status_value VARCHAR;
        BEGIN
            IF OLD.status IS DISTINCT FROM NEW.status
               AND NEW.status = 'cancelled' THEN

                SELECT status
                INTO payment_status_value
                FROM payments
                WHERE order_id = NEW.order_id;

                SELECT delivery_status
                INTO delivery_status_value
                FROM deliveries
                WHERE order_id = NEW.order_id;

                IF payment_status_value IS DISTINCT FROM 'paid'
                   AND delivery_status_value IN ('pending', 'cancelled') THEN
                    PERFORM restore_order_stock(NEW.order_id);
                END IF;
            END IF;

            RETURN NEW;
        END;
        $$;
    """)

    # Триггер 2: восстановление остатков при отмене заказа.
    op.execute("""
        CREATE TRIGGER order_cancel_stock_trigger
        AFTER UPDATE OF status ON orders
        FOR EACH ROW
        EXECUTE FUNCTION trg_restore_stock_on_cancel();
    """)


def downgrade():
    op.execute("""
        DROP TRIGGER IF EXISTS order_cancel_stock_trigger ON orders;
    """)
    op.execute("""
        DROP TRIGGER IF EXISTS order_item_stock_trigger ON order_items;
    """)

    op.execute("""
        DROP FUNCTION IF EXISTS trg_restore_stock_on_cancel();
    """)
    op.execute("""
        DROP FUNCTION IF EXISTS trg_decrease_stock_on_order_item();
    """)
    op.execute("""
        DROP FUNCTION IF EXISTS restore_order_stock(INTEGER);
    """)
    op.execute("""
        DROP FUNCTION IF EXISTS increase_product_stock(INTEGER, INTEGER);
    """)
    op.execute("""
        DROP FUNCTION IF EXISTS decrease_product_stock(INTEGER, INTEGER);
    """)
