---
tags:
  - entity
  - "#NSI"
---

# [[E19_permissible_changes|Матрица допустимых изменений (E19)]]

### Определение
Главный контроллер меню — белый список модификаций, разрешённых для конкретной связки ([[E2_pizza|Пицца (E2)]] + [[E3_size|Размер (E3)]]). Одна запись = одно разрешённое правило. Модификация в позиции заказа ([[E11_position_modification|E11]]) допустима только при наличии соответствующей записи в этой матрице. Для позиций с HALF проверка ADD/REMOVE идёт по матрице той половины, к которой применяется модификация.

### Атрибуты
| Атрибут | Тип | Обяз. | Описание |
|---|---|---|---|
| `change_id` | PK | да | Идентификатор |
| `pizza_id` | FK → [[E2_pizza\|E2]] | да | Пицца-основа |
| `size_id` | FK → [[E3_size\|E3]] | да | Размер |
| `change_type` | enum | да | `ADD` / `REMOVE` / `HALF` |
| `ingredient_id` | FK → [[E5_ingredient\|E5]] | нет | Для ADD/REMOVE (эксклюзивный FK) |
| `pizza_partner_id` | FK → [[E2_pizza\|E2]] | нет | Для HALF (эксклюзивный FK) |
| `max_quantity` | int | нет | Лимит порций для ADD |
| `price_delta` | numeric(10,2) | да | Надбавка/скидка в рублях (для целой пиццы) |
| `valid_from` | date | да | Начало действия правила |
| `valid_to` | date | нет | Конец действия |
| `status` | enum | да | `active` / `archived` |

### Связи
- N:1 → [[E2_pizza|E2]] (основа)
- N:1 → [[E3_size|E3]]
- N:1 → [[E5_ingredient|E5]] (опционально, для ADD/REMOVE)
- N:1 → [[E2_pizza|E2]] (опционально, партнёр для HALF)
- 1:N ← [[E11_position_modification|E11]] (модификации ссылаются на правило)

### Бизнес-правила
- **БП 1.1 (проверка матрицы с учётом половины):** триггер BEFORE INSERT ON [[E11_position_modification|E11]] проверяет наличие активного правила в E19 по связке (`pizza_id`, `size_id`, `change_type`, `ingredient_id` или `pizza_partner_id`). Для ADD/REMOVE `pizza_id` берётся **с учётом `target_half`**:
  - `target_half ∈ {whole, base}` → матрица `E10.pizza_id`;
  - `target_half = partner` → матрица `pizza_partner_id` из HALF-модификации этой позиции.
  
  Для HALF — по связке (`E10.pizza_id`, `size_id`, `HALF`, `pizza_partner_id`).
- **БП 1.2 (эксклюзивность FK):** CHECK-ограничение — `ingredient_id` и `pizza_partner_id` не могут быть заполнены одновременно; один из них обязателен.
- **БП 1.3 (совместимость половин):** для `change_type = HALF`:
  - `pizza_partner_id ≠ pizza_id`;
  - у пиццы-партнёра должен существовать активный [[E4_recipe|E4]] с тем же `size_id`.
- **БП 1.4 (лимиты добавок):** для `change_type = ADD` `max_quantity ≥ 1`; количество в [[E11_position_modification|E11]] не может превышать это значение. `max_quantity` — в **порциях** (см. E11 БП 1.7), лимит одинаков для `whole` и для половины.
- **БП 1.5 (price_delta):** `price_delta` задаётся **для целой пиццы**. Эффективное значение для конкретной модификации вычисляет E11 (БП 1.8):
  - `whole` → `E19.price_delta`;
  - `base`/`partner` → `E19.price_delta × 0.5`;
  - для HALF → `(partner_base × coeff − base_base × coeff) / 2`.
- Правило не удаляется физически — только `status = archived`, чтобы старые [[E11_position_modification|E11]] не теряли ссылку.