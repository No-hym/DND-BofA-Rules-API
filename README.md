# D&D BofA Game API

Данные игровой системы D&D BofA для сайта DND-BofA. Репозиторий выпускает проверенные пакеты JSON через GitHub Release; отдельного HTTP-сервера нет. Каталог содержит классы, подклассы и связанные с прогрессией особенности, действия и основные ресурсы. Механики из исследовательских справочников требуют ручной проверки перед полной автоматизацией.

## Структура

- [DATABASE_SPECIFICATION.md](DATABASE_SPECIFICATION.md) — требования к базе данных (источник истины).
- [API_SPECIFICATION.md](API_SPECIFICATION.md) — как требования выражены в JSON-контракте.
- `BOFA_RULES.md` — игровые правила; `TODO.md` — нерешённые вопросы.
- `schemas/` — JSON Schema Draft 2020-12: общие определения и 17 категорий.
- `ruleset/` — справочники перечислений и таблицы прогрессии (RU/EN).
- `catalog/<категория>/` — объекты каталога (по одному JSON на объект).
- `scripts/bofa_catalog.py` — проверка и сборка; `scripts/check_jsonschema.py` — независимая проверка схем; `tests/` — тесты.
- `dist/` — результат сборки (не коммитится).
- [research/DND_SPECIES_MASTER_LIST.md](research/DND_SPECIES_MASTER_LIST.md) — предоставленный пользователем реестр видов и подвидов.
- [research/species_inventory.json](research/species_inventory.json) — структурированный индекс 91 отдельной записи, источников и известных групп вариантов. Создаётся командой `python scripts/import_species_inventory.py`.
- [research/DND_FEATS_MASTER_CATALOG.md](research/DND_FEATS_MASTER_CATALOG.md) — предоставленный каталог 269 черт; `node scripts/import_feats_catalog.mjs` переносит его в карточки `catalog/feats/`.
- [research/DND_BACKGROUNDS_MASTER_CATALOG.md](research/DND_BACKGROUNDS_MASTER_CATALOG.md) — предоставленный перечень 133 предысторий; `node scripts/import_backgrounds.mjs` повторяет импорт в `catalog/backgrounds/`.

Реестр видов имеет статус `research_inventory`: он предназначен для сверки источников и планирования наполнения. Из 91 записи четыре вида Basic Rules 2024 уже проверены по первоисточнику и добавлены в `catalog/species/`: дварф, орк, полурослик и человек. Их текстовые механики помечены `automation_mode: manual`. Остальные записи пока не входят в выпускной пакет; варианты PHB 2024, старые подрасы, самостоятельные виды MPMM и сеттинговые версии в индексе различаются.

Каталог черт содержит 269 записей восьми категорий. У 23 ранее проверенных черт сохранены подробные двуязычные описания; остальные карточки содержат `catalog_summary_ru` из предоставленного каталога. `source_minimum_level` отражает исходный указатель, а `requirements` — только явно перенесённые ограничения уровня; другие условия сохранены в `prerequisite_text` и `species_prerequisite_text` для ручной проверки. Все черты имеют `automation_mode: manual`. Полный текст правил и точные условия следует сверять с указанным источником, особенно если `summary_needs_source_check` равно `true`.

Каталог предысторий содержит 77 записей редакции 2024 года и 56 старых предысторий без новой версии. `ability_score_options` задаёт три допустимые характеристики, а `ability_score_any: true` — свободный выбор для старой предыстории по правилам совместимости 2024 года. Для всех записей `ability_score_increase_rule` означает +2 к одной и +1 к другой либо +1 к трём разным характеристикам. `feat_id` и `feat_options` ссылаются на карточки черт; `feat_choice_category` допускает выбор из всей категории. `feat_rule_ru` сохраняет формулировку и уточнения исходного перечня. `legacy_feature` — название особенности прежней редакции, не автоматизированная механика. Перечень не содержит владений, начального снаряжения и полного текста особенностей; эти поля не заполнены. Имена оставлены на английском в обоих языковых полях, поскольку переводы названий в перечне отсутствуют.

Категории (`kind`): `weapon`, `armor`, `class`, `subclass`, `species`, `lineage`, `spell`, `ammunition`, `consumable`, `feature`, `action`, `effect`, `resource`, `feat`, `background`, `spell_list`, `spellcasting_table`.

## Добавление объектов

Создайте `catalog/<категория>/<slug>.json` по схеме категории. ID — `<категория>.<slug>` (`weapon.longsword`, `lineage.elf.high`), постоянный и уникальный; поля `name`, `source` обязательны, RU/EN — обязательные языки. Ссылки указываются ID. Версия выпуска — в `manifest.json` и `CHANGELOG.md`.

## Проверка и сборка

```powershell
python scripts/bofa_catalog.py validate
python scripts/check_jsonschema.py
python -m unittest discover -s tests
python scripts/bofa_catalog.py build
python scripts/bofa_catalog.py verify-release
```

Для независимой проверки Draft 2020-12 установите зависимость: `python -m pip install -r requirements-validation.txt`. CI и workflow публикации выполняют обе проверки.

При сборке предыдущий выпуск сохраняется в `dist/backups/` (последние пять). Восстановление: `python scripts/bofa_catalog.py restore --version 0.21.0`. Публикация — ручной workflow `Publish BofA package release`.
