# BofA Game API: контракт пакетов данных

Версия формата: **4**. Этот репозиторий публикует файлы данных, а не HTTP-сервер. Правила игры — `BOFA_RULES.md`, открытые вопросы — `TODO.md`.

## Источники

- `manifest.json` — исходный манифест: `format_version=4`, `ruleset=bofa`, SemVer `version`, языки `["ru","en"]`, `status`, `description`.
- `ruleset/*.json` — системные справочники правил (RU/EN), единый источник перечислений.
- `catalog/<directory>/**/*.json` — по одному самостоятельному объекту на файл.
- `schemas/common/*.schema.json` и `schemas/<directory>/*.schema.json` — JSON Schema Draft 2020-12.
- `examples/` — валидные образцы всех категорий; в сборку не входят.

## Объект

```json
{
  "id": "bofa:weapon:iron-longsword",
  "version": 1,
  "kind": "weapon",
  "name": {"ru": "Железный длинный меч", "en": "Iron Longsword"},
  "description": {"ru": "…", "en": "…"},
  "references": [],
  "data": { }
}
```

- `id` — постоянный идентификатор `bofa:<kind>:<slug>`. Не меняется при переименовании, не переиспользуется после удаления. Смена `kind` — несовместимое изменение и требует нового ID.
- `version` — положительное целое, увеличивается при изменении содержания объекта.
- `name`/`description` — обязательные RU/EN; механика хранится один раз, не дублируется по языкам.
- `references` — явные перекрёстные ссылки (любой вид объекта).
- `data` — payload категории; структура задаётся схемой категории.

## Категории объектов (18)

| kind | Каталог | Назначение |
|---|---|---|
| `weapon` | `weapons` | Оружие: категория владения + вид оружия, атаки и боевые свойства |
| `armor` | `armor` | Доспехи и щиты: лёгкий/средний/тяжёлый/щит |
| `gear` | `gear` | Общее снаряжение: контейнеры, материалы, надеваемые аксессуары, украшения, фокусы |
| `tool` | `tools` | Инструменты: ремесленные, специализированные, музыкальные, игровые, транспорт |
| `consumable` | `consumables` | Расходники: оружейные (включая боеприпасы) / магические / общие |
| `creature` | `creatures` | Существа и противники (варианты, фазы боссов) |
| `spell` | `spells` | Заклинания 0–9 |
| `action` | `actions` | Универсальные действия и способности |
| `class_action` | `class_actions` | Способности классов, подклассов и их уровней |
| `species_action` | `species_actions` | Способности видов, подвидов и их уровней |
| `effect` | `effects` | Переиспользуемые эффекты |
| `resource` | `resources` | Ресурсы (ячейки, ки, боевые ресурсы и т.п.) |
| `species` | `species` | Виды и подвиды |
| `class` | `classes` | Классы и подклассы |
| `background` | `backgrounds` | Предыстории |
| `feat` | `feats` | Черты |
| `recipe` | `recipes` | Рецепты крафта |
| `enchantment` | `enchantments` | Зачарования и открытые проклятия |

Четыре категории `weapon`, `armor`, `gear`, `tool` образуют раздел «Снаряжение»; `consumable` остаётся отдельным видом объекта из-за собственной механики применения, боеприпасы входят в него. Разделы каталога задаёт `ruleset/equipment_sections.json`: «Оружие» → `weapon`, «Броня» → `armor`, «Снаряжение» → `gear` и `consumable`, «Инструменты» → `tool`; каждый вид входит ровно в один раздел.

Оружие, заклинания, расходники, способности и действия противников используют **единую** структуру универсального действия (`$defs.action`), а эффекты — единую структуру `$defs.effect`. Ссылки на снаряжение принимаются к любому из `weapon`/`armor`/`gear`/`tool` (а стартовое имущество — ещё и к `consumable`).

## Классовые и видовые действия

Способности классов, подклассов, видов и подвидов — самостоятельные объекты `class_action` и `species_action`; класс/вид хранит только ссылки `feature_ids` (базовые способности, по уровням `progression`, у подклассов и подвидов). Вложенные `features` в этих объектах запрещены валидатором, чтобы не было двух источников истины.

- `class_action.data`: `class_id` (класс-владелец), необязательный `subclass_slug`, `level` (уровень класса, для базовых способностей — 1, для подкласса — не ниже уровня открытия) и нагрузка: `modifiers`, `proficiencies`, `actions`, `action_ids`, `spell_ids`, `resource_ids`, `effects`, `choices`.
- `species_action.data`: `species_id`, необязательный `subspecies_slug`, `level` (общий уровень персонажа) и та же нагрузка.
- `name`/`description` объекта — название и описание способности; механика хранится в `data`.
- ID детерминированы: `bofa:class_action:<класс>-level-<N>-<i>`, `bofa:class_action:<класс>-<подкласс>-base-<i>`, `bofa:species_action:<вид>-base-<i>`, `bofa:species_action:<вид>-subspecies-<slug>-base-<i>`.

## Классификация снаряжения

Оружие (`weapon.data`) разделяется по двум независимым осям:

- `category` — категория владения: `simple_melee`, `simple_ranged`, `martial_melee`, `martial_ranged` (`ruleset/weapon_categories.json`);
- `family` — вид оружия: `blades`, `axes`, `bludgeons`, `polearms`, `ranged`, `thrown`, `magical`, `unarmed` (`ruleset/weapon_families.json`).

Владение оружием — категория × хват (`grip`); вид оружия на владение не влияет.

`properties` — свойства оружия из `ruleset/weapon_properties.json` (боеприпас, двуручное, дистанция, досягаемость, лёгкое, метательное, перезарядка, тяжёлое, универсальное, фехтовальное, импровизированное). `mastery` — одно свойство искусности из `ruleset/weapon_masteries.json`. `range` (`{normal, long}`, метры) обязательно для оружия со свойствами `ammunition`, `thrown` или `range`; `ammunition_id` ссылается на расходник-боеприпас и обязателен при свойстве `ammunition`. В атаке `target.range` — максимальная дистанция, `data.range.normal` — порог помехи, `data.range.long` — предел атаки.

Доспех (`armor.data.category`) — `light`, `medium`, `heavy`, `shield` (`ruleset/armor_categories.json`). Для `light`/`medium`/`heavy` обязателен `ac`; для `shield` обязателен `ac_bonus` и запрещён базовый `ac`.

Снаряжение (`gear.data.category`) — `container`, `material`, `accessory`, `jewelry`, `focus`, `other` (`ruleset/gear_categories.json`); украшения дополнительно используют `subcategory` из `ruleset/jewelry_subcategories.json` (`accessory`, `relic`).

Инструменты (`tool.data.category`) — `artisan`, `specialized`, `musical`, `gaming`, `transport` (`ruleset/tool_categories.json`).

## Прогрессии

Каждая сущность, которая развивается по уровням, хранит **собственную** независимую прогрессию в поле `data.progression` (массив `progression_entry`, уникальные возрастающие `level`). Прогрессии не наследуются и не выводятся из родителя.

| Сущность | Расположение | Диапазон уровней | Полнота |
|---|---|---|---|
| Класс | `class.data.progression` | 1…предел класса | обязательна, ровно по одному уровню |
| Подкласс | `class.data.subclasses[].progression` | уровень открытия…предел класса | обязательна, уровни не ниже открытия |
| Вид | `species.data.progression` | 1…глобальный предел | необязательна, разрежённая |
| Подвид | `species.data.subspecies[].progression` | 1…глобальный предел | необязательна, разрежённая |

`level` у вида и подвида — общий уровень персонажа, у класса и подкласса — уровень класса. Записи содержат `features`/`feature_ids`, `attribute_increase`, `choices`, `hp_increase`, `resource_gains`, `innate_spells`.

## Справочники правил (`ruleset/`)

Перечисления (массив `entries` с `id` и `name` RU/EN): `attributes` (6), `skills` (18), `damage_types` (13), `conditions` (15), `action_types` (4), `spell_schools` (8), `spell_types` (10), `currencies` (5), `rarities` (6), `weapon_categories` (4), `weapon_families` (8), `weapon_properties` (11), `weapon_masteries` (8), `armor_categories` (4), `gear_categories` (6), `equipment_sections` (4), `creature_types` (14), `creature_sizes` (6), `jewelry_subcategories` (2), `equipment_slots` (10), `proficiency_types` (7), `tool_categories` (5), `senses` (4), `area_shapes` (5), `feat_categories` (8), `background_groups` (8), `class_categories` (4), `alignments` (9).

Политические таблицы: `xp_table` (XP 1–20), `proficiency_bonus` (PB персонажа по диапазонам + формула PB угрозы), `campaign_settings` (переключатели кампании).

Глобальные пределы (максимум персонажа/класса/заклинания/угрозы) хранятся в одном месте и не копируются в схемы категорий.

## Общие структуры

`$defs` в `schemas/common/definitions.schema.json`: `localized`, `id`, `reference`, `price` (null = нет цены, `amounts` + необязательные `alternatives`), `damage_group` (тип/кубики/фикс./не более одной характеристики скейлинга), `healing_group`, `modifier` (сумма/наибольший/уникальный), `proficiency` (навык/оружие×хват/броня/щит/инструмент/язык/спасбросок), `requirements`, `attack`, `saving_throw` (с исходом успеха/провала), `target`/`area`/`duration`, `trigger`, `operation`, `effect`, `action`, `ac`, `container`, `feature`, `progression_entry`, `choice`, `sense`, `restore`, `attribute_bonus`, `damage_change`, `action_counts`, `innate_spell`.

## Боевые параметры

- `ac` (`{base, scaling_attributes}`) — базовый КД (число и/или скейлинг от модификаторов характеристик); `ac_bonus` (у снаряжения) — отдельный фиксированный бонус к КД (щиты, предметы «+N»). Базовый КД не смешивается с бонусом.
- `initiative_bonus` — фиксированный бонус/штраф инициативы (без модификатора характеристики и бонуса мастерства); у классов `initiative_attribute` задаёт характеристику инициативы (по умолчанию ловкость).
- `capacity_bonus` (кг) — дополнительная грузоподъёмность; `STR * 5` учитывается отдельно и в это поле не входит.
- `base_actions` (у классов) — базовое число действий `{action, bonus_action, reaction}` (обычно 1/1/1); `action_bonuses` — дополнительные действия сверх базовых. Итог по каждому типу не ниже 0.
- `attribute_bonuses` (снаряжение/виды/черты/предыстории) — фиксированные изменения шести характеристик; производные бонусы не дублируются в других полях.

## Заклинания и доступность

Уровень заклинания — 0 (заговор) … 9 (предел централизован в схеме и расширяется правкой одного места). Школа (`school`, одно из 8 значений `ruleset/spell_schools.json`) обязательна у каждого заклинания. Доступность обязательна: у заклинания должен быть непустой `class_ids` (классы) и/или `species_ids` (виды, врождённая магия); оба списка непусты, если указаны. Дополнительно `requirements` (уровень/характеристики/владения/черты и т.д.); подклассные заклинания даются через `spell_ids` в чертах подкласса. Врождённая магия видов и подвидов — `innate_spells` (`spell_id` + `uses`/`free`), в том числе по уровням через `progression[].innate_spells`. Владение оружием — всегда «категория × хват» (`grip`). Каждое заклинание несёт обязательное `short_description` (RU/EN, до 200 символов на язык) — краткое описание игровой механики для печатной карточки; полное описание остаётся в `description`.

## Валидация

- **Структура** — встроенный валидатор `bofa_catalog.py` и независимый Draft 2020-12 (`check_jsonschema.py`).
- **Семантика** — принадлежность значений справочникам (тип урона, состояние, школа, редкость, категория оружия/доспеха/снаряжения/инструмента, вид оружия, свойство оружия, свойство искусности), уникальность ID, разрешение ссылок и их типов (включая `species_ids`, `requirements`, `innate_spells`, `spell_ids`, `ammunition_id`, `feature_ids`), владелец `class_action`/`species_action` и его подкласс/подвид, отсутствие циклов в графе зависимостей, полнота и порядок прогрессий класса/подкласса и диапазон прогрессий вида/подвида, обязательные `ac`/`ac_bonus` у доспеха и щита, согласованность `properties` с `range`/`ammunition_id`, монотонность `range.long ≥ range.normal`, фазы только у боссов, уровни усиления выше базового, уровень заклинаний 0–9, владение оружием с хватом.
- Ошибка указывает файл, ID, поле и причину. Данные исправляются в исходниках, не ослаблением схемы.

## Сборка и выпуск

`python scripts/bofa_catalog.py build` повторяет проверку и собирает детерминированные ZIP: пакет `foundation` (правила + схемы) и пакеты категорий `<directory>-001`, `<directory>-002`, … (имя группы — по каталогу `catalog/<directory>`; до 8 МиБ исходных JSON, объект не разбивается). `dist/manifest.json` содержит версию, перечень пакетов, размеры, SHA-256, количество объектов и отсортированный индекс ID; переключается только после полной успешной сборки. `verify-release` сверяет байты, целостность ZIP и индекс. Хранится пять последних локальных рабочих копий; `restore --version` восстанавливает выбранную. `dist/` не коммитится.

Публикация — ручной workflow `Publish BofA package release`; `version` меняется при изменении опубликованных данных или формата, история формата — в `CHANGELOG.md`.

## Приоритет данных (runtime)

Основной объект → переопределение кампании → зафиксированные данные выданного экземпляра → индивидуальные правки экземпляра. Предметы не обновляются автоматически после изменения исходника; заклинания и способности Homebrew обновляются у владельцев вне замороженного боя. Сайт хранит каталог локально, импортирует весь выпуск и атомарно переключает активную версию; этот репозиторий сайт не изменяет.
