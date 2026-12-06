# D&D BofA Game API: контракт базы данных

Версия формата: **6**. Источник требований — [DATABASE_SPECIFICATION.md](DATABASE_SPECIFICATION.md). Репозиторий публикует проверенные файлы данных, а не HTTP-сервер; каталог пока пуст по замыслу — заполняется отдельно.

## Источники

- `manifest.json` — `format_version=6`, `ruleset=bofa`, SemVer `version`, языки `["ru","en"]`, `status`, `description`, `content_source`.
- `ruleset/*.json` — справочники перечислений и таблицы прогрессии (RU/EN).
- `catalog/<category>/*.json` — по одному объекту на файл; каталоги созданы пустыми.
- `schemas/common/*.schema.json` и `schemas/<category>/*.schema.json` — JSON Schema Draft 2020-12.
- `scripts/bofa_catalog.py` — проверка и сборка; `scripts/check_jsonschema.py` — независимая проверка Draft 2020-12.

## Объект

Объект плоский (без обёртки `data`), общие поля и поля категории лежат на одном уровне:

```json
{
  "id": "weapon.longsword",
  "name": {"ru": "Длинный меч", "en": "Longsword"},
  "description": {"ru": "…", "en": "…"},
  "short_description": {"ru": "…", "en": "…"},
  "image": null,
  "icon": null,
  "tags": [],
  "is_homebrew": false,
  "is_active": true,
  "source": "official",
  "category": "martial",
  "weapon_type": "melee",
  "weapon_group": "swords"
}
```

- `id` — постоянный `^<категория>.<slug>$`; префикс обязан совпадать с видом объекта (`weapon.`, `class.`, `spell.` …).
- `name`, `description`, `short_description` — локализованные `{ru, en}`.
- `image`, `icon` — строка или `null`; `tags` — метки поиска.
- `is_homebrew`, `is_active` — пользовательский контент и доступность.
- `source` — обязательный источник контента (правило 26).
- `version` не используется: версионируется весь выпуск через `manifest.version`.

## Категории (18)

| Категория | Каталог | Назначение |
|---|---|---|
| `weapon` | `weapons/` | Оружие: атаки, урон, свойства, мастерство, боеприпасы |
| `armor` | `armor/` | Броня и щиты, расчёт КД, надевание |
| `class` | `classes/` | Классы, создание, прогрессия, магия, мультиклассирование |
| `subclass` | `subclasses/` | Подклассы с собственной прогрессией |
| `species` | `species/` | Виды: размеры, перемещение, чувства, врождённые способности |
| `lineage` | `lineages/` | Подвиды, наследия и происхождения |
| `spell` | `spells/` | Заклинания 0–9 |
| `ammunition` | `ammunition/` | Снаряды и боеприпасы |
| `consumable` | `consumables/` | Расходники: зелья, свитки, яды и др. |
| `feature` | `features/` | Особенности и способности владельцев |
| `action` | `actions/` | Общие активные действия без привязки к классу |
| `action` | `class_actions/` | Действия класса и подклассов; `class_id` обязателен, `subclass_id` задан для подклассов |
| `effect` | `effects/` | Универсальные эффекты |
| `resource` | `resources/` | Ресурсы и их восстановление |
| `feat` | `feats/` | Черты |
| `background` | `backgrounds/` | Предыстории |
| `spell_list` | `spell_lists/` | Списки заклинаний классов |
| `spellcasting_table` | `spellcasting_tables/` | Таблицы магии по уровням |

Каталоги плоские (`catalog/<категория>/`), а таблицы прогрессии лежат в `ruleset/`, а не в отдельной папке `progression/`: так проще валидировать и собирать выпуск. Предложенная в спецификации вложенность `equipment/`, `character/`, `mechanics/`, `magic/` сохранена логически — через список категорий, а не через физические подпапки.

## Общие структуры

`$defs` в [definitions.schema.json](schemas/common/definitions.schema.json): `localized`, `id`, `reference`, `price` (`{amount, currency}`), `attunement`, `formula` (без исполняемого кода), `damage` (кости, тип, `add_ability_modifier`, `critical_behavior`, условия), `healing`, `range`, `duration`, `area`, `targeting`, `attack`, `saving_throw`, `ability_check`, `outcome`, `effect`, `scaling`, `resource_cost`, `usage_limit`, `action_data`, `resource_data`, `recovery`, `spell_grant`, `requirement`, `requirement_group` (`all`/`any`/`not`), `proficiency`, `choice_group`, `sense`, `movement`, `hp_gain`.

Единые правила: расстояния в метрах, масса в килограммах, деньги `cp/sp/gp/pp/ap` (5 валют), модификатор характеристики `floor((score − 10) / 2)`, бонус мастерства — от общего уровня.

## Справочники (`ruleset/`)

Перечисления: `attributes` (6), `damage_types` (13), `rarities` (5), `currencies` (5), `creature_sizes` (6), `senses` (4), `spell_schools` (8), `spell_types` (13), `activation_types` (7), `action_categories` (12), `effect_types` (33), `trigger_events` (22), `requirement_types` (15), `feature_types` (3), `owner_types` (7), `stacking_rules` (4), `usage_methods` (9), `consumable_types` (13), `ammunition_types` (6), `weapon_groups` (9), `weapon_properties` (10), `weapon_masteries` (8), `duration_units` (11), `area_shapes` (6), `target_types` (4), `proficiency_types` (8), `lineage_types` (3), `delivery_types` (4), `automation_modes` (3), `critical_behaviors` (3), `spellcasting_systems` (2), `caster_progressions` (5), `preparation_modes` (4), `recovery_triggers` (7), `level_basis` (2), `consumption_triggers` (4), `conditions` (15).

Таблицы прогрессии: `experience_table` (1–20), `proficiency_bonus` (диапазоны уровней), `multiclass_spell_slots` (ячейки мультикласса 1–20).

Свойства оружия и мастерство хранятся отдельными справочниками с полями `name` и `mechanics`; мастерство проверяется отдельно от свойств.

## Прогрессии

- Класс: `progression` — записи 1…`max_level` без пропусков, `level` — уровень класса.
- Подкласс: `progression` — `class_level` от `unlock_level` до 20, возрастающие уникальные.
- Вид и подвид: `progression` — `character_level` по общему уровню персонажа, возрастающие уникальные.
- Бонус мастерства и общий уровень — из таблиц `ruleset/`.

## Проверки

Структура — `bofa_catalog.py` и `check_jsonschema.py`. Семантика:

1. Уникальные ID, префикс ID соответствует категории.
2. Все ссылки разрешаются; тип ссылки соответствует полю (`class_id` → класс, `class_ids` в заклинании → классы и т.д.).
3. Значения перечислений входят в справочники (школа, тип урона, редкость, валюта, свойство оружия, мастерство, активация, эффект, триггер, требование).
4. Уровни заклинаний 0–9; уровни классов 1–20; прогрессия класса полная.
5. Подкласс ссылается на существующий класс; подвид — на существующий вид.
6. Мастерство не пересекается со свойствами оружия; двуручное оружие требует `hands_required ≥ 2`; оружие с `ammunition` требует типы боеприпасов.
7. Максимальная дистанция не меньше обычной.
8. Ресурс имеет `max_value` или `max_value_formula`; значения неотрицательны.
9. Владелец особенности/ресурса существует и совпадает по типу (`owner_type`/`owner_id`).
10. Дубликаты массивов запрещены (`uniqueItems`); количества и уровни неотрицательны.
11. Формулы — структурированные данные, без исполняемого кода.
12. Циклы в графе ссылок запрещены (рёбра владения не учитываются).

Ошибка указывает файл, ID, поле и причину. Данные исправляются в исходниках, а не ослаблением схемы.

## Сборка и выпуск

`python scripts/bofa_catalog.py build` проверяет каталог и собирает детерминированные ZIP: `foundation` (справочники + схемы) и пакеты категорий `<категория>-001`, … при наличии объектов. `dist/manifest.json` содержит версию, пакеты, размеры, SHA-256, количество объектов и индекс ID. `verify-release` сверяет байты и целостность; `restore --version` восстанавливает локальную копию (хранится пять последних). `dist/` не коммитится.

Публикация — ручной workflow `Publish BofA package release`.

## Данные персонажей

Каталог описывает только правила. Экземпляры персонажей (`characters`, `character_inventory`, `character_equipment`, `character_spell_slots` и т.д. из §14 спецификации) хранит игровой движок/сайт, а не этот репозиторий. Экипировка: голова, плащ, перчатки, броня, штаны, ботинки, 6 слотов украшений, основная рука, дополнительная рука, два слота за спиной; двуручное занимает два слота, щит за спиной даёт половину бонуса КД с округлением вниз.
