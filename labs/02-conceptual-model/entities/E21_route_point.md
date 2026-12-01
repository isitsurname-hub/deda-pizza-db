---
tags:
  - entity
  - "#Logistics"
---

# [[E21_route_point|Точка маршрута (E21)]]

### Определение
Связующая сущность many-to-many между [[E9_order|Заказом (E9)]] и [[E14_courier_route|Маршрутом курьера (E14)]]. Хранит плановую последовательность доставки, фактические времена и результат (доставлен / не доставлен). Именно здесь фиксируется событие недовоза.

### Атрибуты
| Атрибут | Тип | Обяз. | Описание |
|---|---|---|---|
| `point_id` | PK | да | Идентификатор |
| `route_id` | FK → [[E14_courier_route\|E14]] | да | Маршрут |
| `order_id` | FK → [[E9_order\|E9]] | да | Заказ |
| `sequence` | int | да | Порядок точки в маршруте |
| `planned_arrival_at` | timestamp | да | Плановое время прибытия |
| `actual_arrival_at` | timestamp | нет | Фактическое время прибытия |
| `delivery_status` | enum | да | `pending` / `delivered` / `not_delivered` |
| `not_delivered_reason` | varchar(300) | нет | Причина недовоза |
| `comment` | varchar(300) | нет | Комментарий |

### Связи
- N:1 → [[E14_courier_route|E14]]
- N:1 → [[E9_order|E9]]

### Бизнес-правила
- **БП 5.2:** при добавлении точки в маршрут система проверяет, что `planned_arrival_at` заказа укладывается в `E8.min_delivery_time` его зоны.
- **БП 5.3 (недовоз):** при `delivery_status = not_delivered`:
  - заказ не считается завершённым;
  - автоматически создаётся событие [[E12_status_event|E12]] со `status = returned_to_restaurant`;
  - `not_delivered_reason` обязателен.
- CHECK: (`route_id`, `order_id`) уникальна — заказ не может быть в одном маршруте дважды.
- CHECK: (`route_id`, `sequence`) уникальна — последовательность точек внутри маршрута.
- CHECK: `actual_arrival_at IS NULL OR actual_arrival_at >= planned_arrival_at - interval '5 min'` (допуск).
- Один заказ может входить в разные маршруты только в случае возврата и повторной попытки доставки (новый маршрут, новая точка). При этом в старом маршруте `delivery_status = not_delivered`, в новом — `pending`.