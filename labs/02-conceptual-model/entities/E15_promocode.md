---
tags:
  - entity
  - "#Loyalty"
---

# [[E15_promocode|Промокод (E15)]]

### Определение
Справочник правил скидок. Хранит код, тип скидки, ограничения и период действия. Конкретное применение промокода к заказу фиксируется отдельно в [[E20_applied_promocode|Применённом промокоде (E20)]], чтобы история заказов не зависела от последующих изменений правил.

### Атрибуты
| Атрибут | Тип | Обяз. | Описание |
|---|---|---|---|
| `promocode_id` | PK | да | Идентификатор |
| `code` | varchar(50) | да | Код промокода (например, `DEDA10`) |
| `description` | varchar(300) | нет | Описание для клиента |
| `discount_type` | enum | да | `percent` / `fixed` / `free_delivery` |
| `discount_value` | numeric(10,2) | да | Значение скидки (% или рубли) |
| `min_order_amount` | numeric(10,2) | нет | Минимальная сумма заказа для применения |
| `max_discount_amount` | numeric(10,2) | нет | Верхняя граница скидки (для `percent`) |
| `valid_from` | timestamp | да | Начало действия |
| `valid_to` | timestamp | да | Конец действия |
| `usage_limit_total` | int | нет | Общий лимит применений (NULL = без лимита) |
| `usage_limit_per_client` | int | нет | Лимит на одного клиента |
| `compatible_with_bonus` | boolean | да | Совместим ли с оплатой бонусами |
| `status` | enum | да | `active` / `archived` |

### Связи
- 1:N → [[E20_applied_promocode|E20]] (применения к заказам)

### Бизнес-правила
- CHECK: `discount_type = 'percent'` → `0 < discount_value ≤ 100`.
- CHECK: `discount_type = 'fixed'` → `discount_value > 0`.
- CHECK: `valid_to > valid_from`.
- **БП 6.2:** при применении промокода и оплате бонусами итоговая сумма `E9.payable_amount` не может быть ниже 1 рубля.
- Если `compatible_with_bonus = false`, промокод не применяется к заказу, где использовались [[E16_bonus_transaction|бонусные операции]] типа «Списание».
- Промокод активен, если `status = active` и `now BETWEEN valid_from AND valid_to` и не исчерпаны лимиты.
- Нельзя удалить промокод физически, если на него ссылается [[E20_applied_promocode|E20]] — только `status = archived`.