---
tags:
  - entity
  - "#Sales"
---

# [[E9_order|Заказ (E9)]]

### Определение
«Шапка» заказа клиента — документ, объединяющий позиции, оплату, статусную историю, промокоды и бонусные операции. Привязан к конкретному [[E1_restaurant|Ресторану (E1)]] и [[E17_client|Клиенту (E17)]].

### Атрибуты
| Атрибут | Тип | Обяз. | Описание |
|---|---|---|---|
| `order_id` | PK | да | Идентификатор |
| `restaurant_id` | FK → [[E1_restaurant\|E1]] | да | Ресторан, принявший заказ |
| `client_id` | FK → [[E17_client\|E17]] | да | Клиент-заказчик |
| `order_type` | enum | да | `dine_in` / `takeaway` / `delivery` |
| `delivery_address` | varchar(300) | нет | Адрес доставки (обязателен для `delivery`) |
| `delivery_area_id` | FK → [[E8_delivery_area\|E8]] | нет | Зона доставки (для `delivery`) |
| `created_at` | timestamp | да | Момент оформления |
| `planned_ready_at` | timestamp | нет | Плановое время готовности |
| `total_amount` | numeric(10,2) | да | Итог по позициям до скидок |
| `discount_amount` | numeric(10,2) | да | Сумма скидок (промокоды + бонусы) |
| `payable_amount` | numeric(10,2) | да | К оплате, `total_amount − discount_amount` |
| `payment_method` | enum | нет | `cash` / `card` / `online` |
| `paid_at` | timestamp | нет | Момент оплаты |
| `current_status` | enum | да | Денормализация последнего события [[E12_status_event\|E12]] |
| `cancel_reason` | varchar(300) | нет | Причина отмены |

### Связи
- N:1 → [[E1_restaurant|E1]]
- N:1 → [[E17_client|E17]]
- N:1 → [[E8_delivery_area|E8]] (опционально)
- 1:N → [[E10_order_item|E10]]
- 1:N → [[E12_status_event|E12]]
- 1:N → [[E20_applied_promocode|E20]]
- 1:N → [[E16_bonus_transaction|E16]]
- 1:N → [[E21_route_point|E21]] (через точки маршрута)

### Бизнес-правила
- **БП 3.1:** `current_status` не меняется произвольно — он всегда равен типу последнего по времени события [[E12_status_event|E12]] этого заказа. Обновляется триггером.
- **БП 5.1:** при `order_type = delivery` заказ привязывается к ресторану только если `delivery_address` попадает в активную [[E8_delivery_area|E8]] этого ресторана. `delivery_area_id` обязателен.
- **БП 6.2:** `payable_amount` не может быть меньше 1 рубля. CHECK: `payable_amount >= 1`.
- **БП 2.1:** после оформления `total_amount`, `discount_amount` и `payable_amount` фиксируются; UPDATE запрещён.
- `paid_at` заполняется одновременно с событием «Оплачен» в [[E12_status_event|E12]].
- Если `current_status = cancelled`, `cancel_reason` обязателен.