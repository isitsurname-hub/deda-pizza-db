---
tags:
  - entity
  - "#Inventory"
---

# [[E7_ingredient_batch|Партия ингредиента (E7)]]

### Определение
Отдельная партия [[E5_ingredient|Ингредиента (E5)]], поступившая или произведённая одновременно. Именно по партиям ведётся учёт остатков и списание по методу FEFO.

### Атрибуты
| Атрибут | Тип | Обяз. | Описание |
|---|---|---|---|
| `batch_id` | PK | да | Идентификатор |
| `ingredient_id` | FK → [[E5_ingredient\|E5]] | да | Ингредиент |
| `batch_number` | varchar(50) | да | Номер партии |
| `manufactured_at` | date | нет | Дата производства |
| `received_at` | date | да | Дата поступления |
| `expire_at` | date | нет | Срок годности |
| `quantity` | numeric(12,3) | да | Поступившее количество |
| `remaining` | numeric(12,3) | да | Текущий остаток |
| `status` | enum | да | `active` / `depleted` / `expired` / `written_off` |

### Связи
- N:1 → [[E5_ingredient|E5]]
- 1:N → [[E13_ingredient_writeoff|E13]] (списания именно из этой партии)

### Бизнес-правила
- **БП 4.2 (FEFO):** списание всегда идёт из партии с наименьшим `expire_at` среди активных партий того же `ingredient_id`. Если в партии не хватает остатка — берётся следующая по сроку, и создаётся **отдельная запись** [[E13_ingredient_writeoff|E13]] на каждую партию.
- CHECK: `remaining ≥ 0` и `remaining ≤ quantity`.
- `status = depleted` выставляется триггером при `remaining = 0`.
- `status = expired` — по расписанию, если `expire_at < today`. Просроченная партия не участвует в FEFO, но остаётся в БД.
- Единица измерения `quantity`/`remaining` совпадает с `E5.unit` (CHECK через триггер).
- Нельзя изменить `ingredient_id` или `quantity` после поступления партии.