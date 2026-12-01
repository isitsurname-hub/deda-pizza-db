---
tags:
  - entity
  - "#Logistics"
---

# [[E14_courier_route|Маршрут курьера (E14)]]

### Определение
Путевой лист [[E18_employee|Курьера (E18)]] на смену. Один маршрут может включать несколько заказов, если их плановые времена и география совместимы. Фактическая последовательность и времена фиксируются в точках маршрута [[E21_route_point|E21]].

### Атрибуты
| Атрибут            | Тип                        | Обяз. | Описание                                              |
| ------------------ | -------------------------- | ----- | ----------------------------------------------------- |
| `route_id`         | PK                         | да    | Идентификатор                                         |
| `restaurant_id`    | FK → [[E1_restaurant\|E1]] | да    | Ресторан, из которого стартует курьер                 |
| `courier_id`       | FK → [[E18_employee\|E18]] | да    | Курьер (роль `courier`)                               |
| `route_date`       | date                       | да    | Дата маршрута                                         |
| `planned_start_at` | timestamp                  | да    | Плановое начало                                       |
| `actual_start_at`  | timestamp                  | нет   | Фактическое начало                                    |
| `planned_end_at`   | timestamp                  | нет   | Плановое окончание                                    |
| `actual_end_at`    | timestamp                  | нет   | Фактическое окончание                                 |
| `status`           | enum                       | да    | `planned` / `in_progress` / `completed` / `cancelled` |
| `comment`          | varchar(300)               | нет   | Комментарий                                           |

### Связи
- N:1 → [[E1_restaurant|E1]]
- N:1 → [[E18_employee|E18]]
- 1:N → [[E21_route_point|E21]] (точки маршрута)

### Бизнес-правила
- Курьер обязательно имеет роль `courier` (см. [[E18_employee|E18]]).
- **БП 5.2:** в маршрут можно добавить заказ только если плановое время прибытия по нему укладывается в норматив зоны доставки [[E8_delivery_area|E8]].
- CHECK: `actual_start_at IS NULL OR actual_start_at >= planned_start_at`.
- CHECK: `actual_end_at IS NULL OR actual_end_at >= actual_start_at`.
- В один момент времени у курьера не более одного активного маршрута (`status = in_progress`).
- Нельзя удалить маршрут, если по нему есть выполненные точки — только `status = cancelled`.