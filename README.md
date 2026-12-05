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
