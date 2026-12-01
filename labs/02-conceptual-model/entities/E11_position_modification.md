---
tags:
  - entity
  - "#Sales"
---

# [[E11_position_modification|Модификация позиции (E11)]]

### Определение
Изменение, выбранное клиентом для конкретной позиции заказа. Реализуется через эксклюзивный внешний ключ: либо ссылка на [[E5_ingredient|Ингредиент (E5)]] (для ADD/REMOVE), либо на [[E2_pizza|Пиццу]]-партнёра (для HALF). Модификация допустима только при наличии соответствующего правила в [[E19_permissible_changes|Матрице (E19)]]. Для позиций с HALF модификации ADD/REMOVE привязываются к конкретной половине через `target_half`.

### Атрибуты
| Атрибут | Тип | Обяз. | Описание |
|---|---|---|---|
| `modification_id` | PK | да | Идентификатор |
| `order_item_id` | FK → [[E10_order_item\|E10]] | да | Позиция заказа |
| `change_id` | FK → [[E19_permissible_changes\|E19]] | да | Правило, по которому применена модификация |
| `change_type` | enum | да | `ADD` / `REMOVE` / `HALF` |
| `ingredient_id` | FK → [[E5_ingredient\|E5]] | нет | Для ADD/REMOVE |
| `pizza_partner_id` | FK → [[E2_pizza\|E2]] | нет | Для HALF |
| `target_half` | enum | да | `whole` / `base` / `partner` — к какой половине относится ADD/REMOVE |
| `quantity` | int | нет | Количество порций для ADD |
| `price_delta` | numeric(10,2) | да | Снимок **эффективного** `price_delta` на момент заказа (с учётом ×0.5 для половин) |
| `created_at` | timestamp | да | Момент добавления |

### Связи
- N:1 → [[E10_order_item|E10]]
- N:1 → [[E19_permissible_changes|E19]]
- N:1 → [[E5_ingredient|E5]] (опционально)
- N:1 → [[E2_pizza|E2]] (опционально)

### Бизнес-правила
- **БП 1.1 (белый список):** триггер BEFORE INSERT проверяет наличие активного правила в [[E19_permissible_changes|E19]] по связке (`pizza_id`, `size_id`, `change_type`, `ingredient_id` или `pizza_partner_id`). Для ADD/REMOVE `pizza_id` берётся **с учётом `target_half`**: `base`/`whole` → `E10.pizza_id`; `partner` → `pizza_partner_id` из HALF-модификации этой позиции. Без правила — вставка запрещена.
- **БП 1.2 (эксклюзивность):** CHECK — `ingredient_id` и `pizza_partner_id` не могут быть заполнены одновременно; один из них обязателен в зависимости от `change_type`:
  - `ADD` / `REMOVE` → заполнен `ingredient_id`;
  - `HALF` → заполнен `pizza_partner_id`.
- **БП 1.3 (совместимость половин):** для HALF пицца-партнёр должна иметь тот же `size_id`, что и позиция, и не совпадать с основной пиццей. Проверка — через [[E19_permissible_changes|E19]].
- **БП 1.4 (привязка к половине):** для `change_type = ADD/REMOVE` атрибут `target_half` обязателен:
  - если в позиции **нет** HALF — `target_half = whole` (единственный допустимый вариант);
  - если в позиции **есть** HALF — `target_half ∈ {base, partner}`. `whole` при наличии HALF **запрещён** (триггер BEFORE INSERT).
  - для `change_type = HALF` `target_half = whole` (поле NOT NULL, значение фиксировано).
- **БП 1.5 (уникальность с учётом половины):** (`order_item_id`, `change_type`, `ingredient_id`, `target_half`) уникальна — нельзя добавить/убрать один ингредиент дважды на одну и ту же половину.
- **БП 1.6 (запрет REMOVE+ADD на одной половине):** для одной и той же пары (`ingredient_id`, `target_half`) нельзя одновременно иметь REMOVE и ADD — триггер BEFORE INSERT отклоняет вторую модификацию.
- **БП 1.7 (порция ADD):** 1 порция = `E6.quantity` этого ингредиента в рецепте **той половины**, к которой применяется ADD:
  - `target_half = whole` → `E6.quantity` без множителя;
  - `target_half ∈ {base, partner}` → `E6.quantity × 0.5` (порция калибруется под половину площади).
  
  `max_quantity` в [[E19_permissible_changes|E19]] — лимит **порций** (не граммов); проверка `E11.quantity ≤ E19.max_quantity` одинакова для обеих ситуаций.
- **БП 1.8 (price_delta с учётом половины):** снимок `price_delta` в E11 фиксирует **эффективное** значение:
  - `target_half = whole` → `E19.price_delta`;
  - `target_half ∈ {base, partner}` → `E19.price_delta × 0.5`;
  - для HALF → `(partner_base × coeff − base_base × coeff) / 2` (в формуле `unit_price` E10 не участвует, см. E10).
- **БП 1.9 (лимиты добавок):** для `change_type = ADD` `quantity` не превышает `E19.max_quantity` (CHECK через триггер).
- **Половинки:** HALF означает «разрезать пиццу пополам и вторую половину сделать из пиццы-партнёра». ADD/REMOVE при наличии HALF **обязаны** быть привязаны к половине (`base` или `partner`) — они не действуют на пиццу целиком.
- **БП 1.10 (не более одной HALF):** не более одной HALF-модификации на позицию (CHECK через триггер): иначе получается «три половины». Для HALF `quantity` не заполняется.
- `price_delta` — снимок на момент заказа. Даже если правило в E19 потом изменится, цена модификации в этом заказе останется прежней (БП 2.1 E10).