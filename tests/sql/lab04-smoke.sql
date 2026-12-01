SET LOCAL search_path TO deda_pizza, pg_catalog;

DO $$
BEGIN
    IF (SELECT count(*) FROM information_schema.tables WHERE table_schema = 'deda_pizza') <> 21 THEN
        RAISE EXCEPTION 'Expected 21 tables';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM customer_order) THEN
        RAISE EXCEPTION 'Generated dataset is empty';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM customer_order AS orders
        LEFT JOIN (
            SELECT DISTINCT ON (order_id) order_id, status
            FROM status_event
            ORDER BY order_id, event_time DESC, event_id DESC
        ) AS latest USING (order_id)
        WHERE latest.status IS DISTINCT FROM orders.current_status
    ) THEN
        RAISE EXCEPTION 'Order status differs from its latest event';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM customer_order AS orders
        LEFT JOIN order_item USING (order_id)
        GROUP BY orders.order_id
        HAVING sum(order_item.total_price) IS DISTINCT FROM orders.total_amount
    ) THEN
        RAISE EXCEPTION 'Order total differs from its items';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM client
        LEFT JOIN (
            SELECT client_id, sum(amount) AS amount
            FROM bonus_transaction
            WHERE operation_type = 'accrual'
            GROUP BY client_id
        ) AS accrual USING (client_id)
        WHERE bonus_balance <> COALESCE(accrual.amount, 0)
    ) THEN
        RAISE EXCEPTION 'Bonus balance differs from generated accruals';
    END IF;
    IF EXISTS (
        SELECT 1 FROM ingredient_batch AS batch
        WHERE batch.quantity - batch.remaining <> COALESCE((
            SELECT sum(quantity) FROM ingredient_writeoff WHERE batch_id = batch.batch_id
        ), 0)
    ) THEN
        RAISE EXCEPTION 'Stock balance differs from generated writeoffs';
    END IF;

    BEGIN
        UPDATE ingredient_batch SET remaining = -1 WHERE batch_id = -1;
        RAISE EXCEPTION 'Negative stock was accepted';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
    BEGIN
        UPDATE order_item SET recipe_id = -1 WHERE recipe_id = -3;
        IF FOUND THEN
            RAISE EXCEPTION 'Recipe from another pizza was accepted';
        END IF;
    EXCEPTION WHEN foreign_key_violation THEN
        NULL;
    END;
    BEGIN
        DELETE FROM restaurant WHERE restaurant_id = -1;
        RAISE EXCEPTION 'Deletion of a referenced restaurant was accepted';
    EXCEPTION WHEN restrict_violation OR foreign_key_violation THEN
        NULL;
    END;
END $$;

SELECT current_database() AS database, current_setting('server_version') AS server_version;
SELECT (SELECT count(*) FROM customer_order) AS orders,
       (SELECT count(*) FROM status_event) AS status_events,
       (SELECT count(*) FROM position_modification) AS modifications,
       (SELECT count(*) FROM route_point) AS route_points,
       (SELECT count(*) FROM ingredient_writeoff) AS writeoffs,
       (SELECT count(*) FROM applied_promocode) AS applied_promocodes,
       (SELECT count(*) FROM bonus_transaction) AS bonus_transactions;
