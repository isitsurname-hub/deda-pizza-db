---
tags:
  - entity
  - "#NSI"
---

# [[E3_size|Размер (E3)]]

### Определение
Допустимый размер пиццы или другой позиции меню. Справочник, общий для всей сети.

### Атрибуты
| Атрибут | Тип | Обяз. | Описание |
|---|---|---|---|
| `size_id` | PK | да | Идентификатор |
| `name` | varchar(20) | да | «25 см», «30 см», «40 см» |
| `diameter_cm` | numeric(5,1) | нет | Диаметр (для пиццы) |
| `volume_ml` | numeric(7,2) | нет | Объём (для не-пиццы) |
| `price_coefficient` | numeric(4,2) | да | Коэффициент к базовой цене рецепта |
| `status` | enum | да | `active` / `archived` |

### Связи
- 1:N → [[E4_recipe|E4]]
- 1:N → [[E19_permissible_changes|E19]]

### Бизнес-правила
- **БП 1.3:** при HALF обе пиццы обязаны иметь одинаковый `size_id`.
- `price_coefficient` используется при расчёте цены позиции: `E4.base_price × E3.price_coefficient + Σ price_delta`.
- CHECK: хотя бы одно из полей `diameter_cm` / `volume_ml` заполнено.
- Нельзя удалить размер физически, если на него есть ссылки в [[E4_recipe|E4]] или [[E19_permissible_changes|E19]] — только `status = archived`.