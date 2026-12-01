---
tags:
  - entity
  - "#Sales"
---

# [[E10_order_item|Позиция заказа (E10)]]

### Определение
Конкретная строка в чеке заказа: пицца, размер и ссылка на конкретную версию рецепта. Фиксирует цену на момент оформления, что обеспечивает иммутабельность уже оформленных заказов при изменении меню.

### Атрибуты
| Атрибут         | Тип                    | Обяз. | Описание                                       |
| --------------- | ---------------------- | ----- | ---------------------------------------------- |
| `order_item_id` | PK                     | да    | Идентификатор                                  |
| `order_id`      | FK → [[E9_order\|E9]]  | да    | Заказ                                          |
| `pizza_id`      | FK → [[E2_pizza\|E2]]  | да    | Пицца (основа)                                 |
| `size_id`       | FK → [[E3_size\|E3]]   | да    | Размер                                         |
| `recipe_id`     | FK → [[E4_recipe\|E4]] | да    | **Конкретная версия рецепта** на момент заказа |
| `quantity`      | int                    | да    | Количество таких пицц                          |
| `unit_price`    | numeric(10,2)          | да    | Цена за 1 шт. с учётом модификаций             |
| `total_price`   | numeric(10,2)          | да    | `unit_price × quantity`                        |
| `comment`       | varchar(300)           | нет   | Комментарий повару                             |

### Связи
- N:1 → [[E9_order|E9]]
- N:1 → [[E2_pizza|E2]]
- N:1 → [[E3_size|E3]]
- N:1 → [[E4_recipe|E4]] (фиксирует версию)
- 1:N → [[E11_position_modification|E11]]
- 1:N → [[E13_ingredient_writeoff|E13]] (списания по этой позиции)

### Бизнес-правила
- **БП 2.1 (иммутабельность):** `recipe_id`, `unit_price` и `total_price` фиксируются на момент оформления. UPDATE запрещён. Изменение [[E4_recipe|E4]] создаёт новую версию и не влияет на существующие E10.
- Ссылка на `recipe_id` должна соответствовать паре (`pizza_id`, `size_id`): CHECK через триггер BEFORE INSERT.
- `quantity ≥ 1` (CHECK).
- **Расчёт `unit_price`:**
  - **Без HALF:** `unit_price = E4.base_price × E3.price_coefficient + Σ E11.price_delta` по всем ADD/REMOVE с `target_half = whole`.
  - **С HALF:** `unit_price = (E4.base_price × E3.price_coefficient + partner_recipe.base_price × E3.price_coefficient) / 2 + Σ E11.price_delta` по всем ADD/REMOVE (с учётом `target_half = base`/`partner`). `price_delta` HALF-модификации в сумму **не входит** — она уже учтена в среднем. HALF-модификация хранит `price_delta` для снимка, но в формуле цены не участвует.
- **БП (иммутабельность позиции):** нельзя удалить или изменить позицию после появления в истории заказа события `cooking_started` ([[E12_status_event|E12]]). Наличие записей [[E13_ingredient_writeoff|E13]] критерием **не является** — они создаются только при `completed` или `cancelled` (см. E13, БП 4.3).