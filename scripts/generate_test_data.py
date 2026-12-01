"""Generate reproducible synthetic orders for the Lab 4 seed catalog."""

import argparse
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from random import Random


CATALOG = (
    (-2, -1, -1, 420),
    (-3, -2, -1, 500),
    (-4, -1, -2, 550),
    (-5, -2, -2, 650),
)

RECIPE_NORMS = {
    -2: {-1: 200, -2: 50, -3: 75},
    -3: {-1: 200, -2: 50, -3: 70, -4: 55},
    -4: {-1: 260, -2: 60, -3: 95},
    -5: {-1: 260, -2: 60, -3: 90, -4: 70},
}

COLUMNS = {
    "client": "client_id, full_name, phone, bonus_balance, registered_at",
    "customer_order": (
        "order_id, restaurant_id, client_id, order_type, delivery_address, "
        "delivery_area_id, created_at, planned_ready_at, total_amount, "
        "discount_amount, payable_amount, payment_method, paid_at, current_status, cancel_reason"
    ),
    "order_item": "order_item_id, order_id, pizza_id, size_id, recipe_id, quantity, unit_price, total_price",
    "position_modification": (
        "order_item_id, size_id, change_id, change_type, ingredient_id, pizza_partner_id, partner_recipe_id, "
        "target_half, quantity, price_delta, created_at"
    ),
    "status_event": "order_id, status, employee_id, event_time, reason",
    "ingredient_writeoff": "restaurant_id, ingredient_id, batch_id, order_item_id, quantity, reason, comment, created_at",
    "courier_route": (
        "route_id, restaurant_id, courier_id, route_date, planned_start_at, "
        "actual_start_at, planned_end_at, actual_end_at, status"
    ),
    "route_point": (
        "route_id, order_id, sequence, planned_arrival_at, actual_arrival_at, "
        "delivery_status, not_delivered_reason"
    ),
    "applied_promocode": (
        "order_id, promocode_id, code_snapshot, discount_type_snapshot, "
        "discount_value_snapshot, discount_amount, applied_at"
    ),
    "bonus_transaction": "client_id, order_id, operation_type, amount, balance_after, created_at",
}


def sql_literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, (int, Decimal)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def ingredient_use(recipe, modification):
    norms = RECIPE_NORMS[recipe]
    amounts = {ingredient: Decimal(amount) for ingredient, amount in norms.items()}
    if modification is None:
        return amounts

    _, kind, ingredient, _, partner_recipe, _, portions, _ = modification
    if kind == "HALF":
        partner = RECIPE_NORMS[partner_recipe]
        return {
            key: Decimal(norms.get(key, 0) + partner.get(key, 0)) / 2
            for key in sorted(norms.keys() | partner.keys(), reverse=True)
        }
    if kind == "ADD":
        amounts[ingredient] += portions * norms[ingredient]
    else:
        amounts.pop(ingredient)
    return amounts


def build_rows(order_count, seed):
    random = Random(seed)
    rows = {table: [] for table in COLUMNS}
    client_count = max(10, (order_count + 2) // 3)
    balances = [0] * client_count
    start = datetime(2026, 10, 5, 12)
    stock_used = {ingredient: Decimal(0) for ingredient in (-1, -2, -3, -4)}

    for number in range(1, order_count + 1):
        order_id = -number
        client_index = random.randrange(client_count - 1)
        client_id = -(client_index + 1)
        center = random.randrange(2) == 0
        restaurant, manager, courier = (-1, -1, -2) if center else (-2, -3, -4)
        address = "Москва, ул. Тверская, 1" if center else "Москва, Ленинградский проспект, 10"
        recipe, pizza, size, price = random.choice(CATALOG)
        quantity = random.randint(1, 3)
        created = start + timedelta(minutes=(number - 1) * 14400 / order_count)
        paid = created + timedelta(minutes=2)
        cooking = paid + timedelta(minutes=3)
        ready = cooking + timedelta(minutes=random.randint(7, 24))
        delivered = ready + timedelta(minutes=20)
        kind = random.choice(("delivery", "takeaway", "dine_in"))
        outcome = random.randrange(10)
        state = "completed"
        reason = None
        mod = None

        if recipe == -2 and number % 3 == 0:
            mod, price = (-1, "ADD", -3, None, None, "whole", 1, 50), price + 50
        elif recipe == -2 and number % 3 == 1:
            mod, price = (-3, "HALF", None, -2, -3, "whole", None, 40), price + 40
        elif recipe == -3 and number % 3 == 0:
            mod, price = (-2, "REMOVE", -4, None, None, "whole", None, -30), price - 30

        if outcome == 0:
            state, reason = "cancelled", "Отмена до начала приготовления"
        elif kind == "delivery" and outcome == 1:
            state, reason = "returned_to_restaurant", "Клиент не вышел на связь"

        total = price * quantity
        discount = Decimal(total) / 10 if number % 5 == 0 else Decimal(0)
        applied_discount = Decimal(0) if state == "cancelled" else discount
        cooked_then_cancelled = state == "cancelled" and number % 2 == 0
        if cooked_then_cancelled:
            reason = "Отмена после начала приготовления"
        pay_at = None if state == "cancelled" and not cooked_then_cancelled else paid
        rows["customer_order"].append((
            order_id, restaurant, client_id, kind, address if kind == "delivery" else None,
            restaurant if kind == "delivery" else None, created, ready, total,
            applied_discount, total - applied_discount, "card" if pay_at else None, pay_at,
            state, reason if state == "cancelled" else None,
        ))
        rows["order_item"].append((order_id, order_id, pizza, size, recipe, quantity, price, total))
        if mod:
            rows["position_modification"].append((order_id, size, *mod, created))
        rows["status_event"].append((order_id, "accepted", manager, created, None))
        if state == "cancelled":
            if cooked_then_cancelled:
                rows["status_event"].extend((
                    (order_id, "paid", manager, paid, None),
                    (order_id, "cooking_started", manager, cooking, None),
                ))
            cancelled_at = ready if cooked_then_cancelled else paid
            rows["status_event"].append((order_id, state, manager, cancelled_at, reason))
        else:
            rows["status_event"].extend((
                (order_id, "paid", manager, paid, None),
                (order_id, "cooking_started", manager, cooking, None),
                (order_id, "ready", manager, ready, None),
            ))
            if kind == "delivery":
                departure = ready + timedelta(minutes=2)
                rows["status_event"].append((order_id, "handed_to_courier", courier, departure, None))
                rows["courier_route"].append((
                    order_id, restaurant, courier, departure.date(), departure, departure, delivered, delivered, "completed",
                ))
                rows["route_point"].append((
                    order_id, order_id, 1, delivered, delivered,
                    "delivered" if state == "completed" else "not_delivered", reason,
                ))
            rows["status_event"].append((order_id, state, courier if kind == "delivery" else manager, delivered, reason))
        if state == "completed" or cooked_then_cancelled:
            writeoff_reason = "cancellation" if cooked_then_cancelled else "production"
            writeoff_time = cancelled_at if cooked_then_cancelled else delivered
            for ingredient, amount in ingredient_use(recipe, mod).items():
                used = amount * quantity
                stock_used[ingredient] += used
                rows["ingredient_writeoff"].append((
                    restaurant, ingredient, ingredient, order_id, used, writeoff_reason,
                    reason if cooked_then_cancelled else None, writeoff_time,
                ))
        if discount:
            rows["applied_promocode"].append((order_id, -1, "DEDA10", "percent", 10, discount, created))

        if state == "completed":
            accrual = max(1, int((total - discount) / 20))
            rows["bonus_transaction"].append((client_id, order_id, "accrual", accrual, None, delivered))

    rows["bonus_transaction"].sort(key=lambda row: row[-1])
    for index, (client_id, order_id, operation, amount, _, happened_at) in enumerate(rows["bonus_transaction"]):
        client_index = -client_id - 1
        balances[client_index] += amount
        rows["bonus_transaction"][index] = (client_id, order_id, operation, amount, balances[client_index], happened_at)

    for index, balance in enumerate(balances):
        rows["client"].append((
            -(index + 1), f"Тестовый клиент {index + 1}", f"+7999{index:07d}",
            balance, start - timedelta(days=30),
        ))
    return rows, stock_used


def write_dataset(output, rows, stock_used):
    with output.open("w", encoding="utf-8", newline="\n") as sql:
        sql.write("SET LOCAL search_path TO deda_pizza, pg_catalog;\n")
        for table, records in rows.items():
            columns = COLUMNS[table]
            for start in range(0, len(records), 500):
                batch = records[start:start + 500]
                values = (f"({', '.join(map(sql_literal, row))})" for row in batch)
                sql.write(f"INSERT INTO {table} ({columns}) VALUES\n")
                sql.write(",\n".join(values) + ";\n")
        for batch, amount in stock_used.items():
            sql.write(
                f"UPDATE ingredient_batch SET remaining = remaining - {amount} WHERE batch_id = {batch};\n"
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--orders", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=79)
    args = parser.parse_args()
    if not 1 <= args.orders <= 100_000:
        parser.error("--orders must be between 1 and 100000")
    rows, stock_used = build_rows(args.orders, args.seed)
    write_dataset(args.output, rows, stock_used)


if __name__ == "__main__":
    main()
