BEGIN;
SET LOCAL search_path TO deda_pizza, pg_catalog;

CREATE FUNCTION pg_temp.expect_error(statement text, expected_state text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    BEGIN
        EXECUTE statement;
    EXCEPTION WHEN OTHERS THEN
        IF SQLSTATE = expected_state THEN
            RETURN;
        END IF;
        RAISE;
    END;
    RAISE EXCEPTION 'Expected SQLSTATE % for %', expected_state, statement;
END;
$$;

SELECT pg_temp.expect_error(
    $sql$UPDATE recipe SET base_price = 'NaN' WHERE recipe_id = -2$sql$, '23514');
SELECT pg_temp.expect_error(
    $sql$UPDATE ingredient_batch SET remaining = quantity + 0.001 WHERE batch_id = -1$sql$, '23514');
SELECT pg_temp.expect_error(
    $sql$UPDATE ingredient_batch SET remaining = 0 WHERE batch_id = -1$sql$, '23514');
SELECT pg_temp.expect_error(
    $sql$UPDATE recipe SET status = 'active' WHERE recipe_id = -1$sql$, '23505');
SELECT pg_temp.expect_error(
    $sql$UPDATE ingredient_quantity SET unit = 'ml' WHERE ingredient_id = -1$sql$, '23503');
SELECT pg_temp.expect_error(
    $sql$UPDATE position_modification SET partner_recipe_id = NULL WHERE change_type = 'HALF'$sql$, '23514');
SELECT pg_temp.expect_error(
    $sql$UPDATE position_modification SET partner_recipe_id = -5 WHERE change_type = 'HALF'$sql$, '23503');
SELECT pg_temp.expect_error(
    $sql$UPDATE position_modification SET ingredient_id = -4 WHERE change_type = 'ADD'$sql$, '23503');
SELECT pg_temp.expect_error(
    $sql$UPDATE position_modification SET quantity = NULL WHERE change_type = 'ADD'$sql$, '23514');
INSERT INTO permissible_change (
    change_id, pizza_id, size_id, change_type, ingredient_id, max_quantity, price_delta, valid_from
) VALUES (-100, -1, -2, 'ADD', -3, 3, 50, '2026-01-01');
SELECT pg_temp.expect_error(
    $sql$UPDATE position_modification SET change_id = -100 WHERE change_type = 'ADD'$sql$, '23503');
SELECT pg_temp.expect_error(
    $sql$UPDATE customer_order SET delivery_area_id = -2
         WHERE restaurant_id = -1 AND order_type = 'delivery'$sql$, '23503');
SELECT pg_temp.expect_error(
    $sql$UPDATE customer_order SET payable_amount = 0, discount_amount = total_amount$sql$, '23514');
SELECT pg_temp.expect_error(
    $sql$UPDATE route_point SET actual_arrival_at = planned_arrival_at - interval '5 minutes 1 second'$sql$, '23514');

-- Exact boundaries are valid and these updates are rolled back.
UPDATE route_point SET actual_arrival_at = planned_arrival_at - interval '5 minutes';
UPDATE ingredient_batch SET remaining = 0, status = 'depleted' WHERE batch_id = -1;
UPDATE customer_order SET payable_amount = 1, discount_amount = total_amount - 1;
ROLLBACK;

BEGIN;
SET LOCAL search_path TO deda_pizza, pg_catalog;
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM customer_order AS orders
        WHERE discount_amount IS DISTINCT FROM (
            SELECT COALESCE(sum(promo.discount_amount), 0)
            FROM applied_promocode AS promo
            WHERE promo.order_id = orders.order_id AND orders.current_status <> 'cancelled'
        )
    ) THEN
        RAISE EXCEPTION 'Generated discounts include cancelled orders or do not match applied promotions';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM ingredient_writeoff WHERE reason = 'cancellation')
        OR NOT EXISTS (SELECT 1 FROM customer_order WHERE current_status = 'returned_to_restaurant')
        OR (SELECT count(DISTINCT ingredient_id) FROM ingredient_writeoff) <> 4 THEN
        RAISE EXCEPTION 'Expected post-cooking cancellation, returns and all fixture ingredients';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM ingredient_writeoff AS writeoff
        JOIN order_item USING (order_item_id)
        JOIN customer_order USING (order_id)
        WHERE (writeoff.reason, customer_order.current_status) NOT IN (
            ('production', 'completed'), ('cancellation', 'cancelled')
        ) OR NOT EXISTS (
            SELECT 1 FROM status_event
            WHERE status_event.order_id = customer_order.order_id AND status = 'cooking_started'
        )
    ) THEN
        RAISE EXCEPTION 'Generated writeoff belongs to an ineligible order';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM position_modification AS modification
        JOIN order_item USING (order_item_id)
        JOIN ingredient_quantity AS base ON base.recipe_id = order_item.recipe_id AND base.ingredient_id = -3
        JOIN ingredient_quantity AS partner ON partner.recipe_id = modification.partner_recipe_id AND partner.ingredient_id = -3
        JOIN ingredient_writeoff AS writeoff ON writeoff.order_item_id = order_item.order_item_id
        WHERE modification.change_type = 'HALF' AND writeoff.ingredient_id = -3
          AND writeoff.quantity <> (base.quantity + partner.quantity) * order_item.quantity / 2
    ) THEN
        RAISE EXCEPTION 'Generated HALF writeoffs do not match the two recipe versions';
    END IF;
END $$;
COMMIT;
