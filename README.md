# BofA Game API

Данные собственной игровой системы BofA для сайта DND-BofA. Репозиторий выпускает проверенные пакеты JSON через GitHub Release; отдельного HTTP-сервера нет. Рабочий каталог пока пуст: игровые объекты добавляются после утверждения их правил и содержания.

## Структура

- `BOFA_RULES.md` — утверждённые игровые правила; `TODO.md` — вопросы без решения.
- `API_SPECIFICATION.md` — формат объектов и пакетов; `CHANGELOG.md` — история формата.
- `schemas/` — схемы JSON (общие определения + 18 категорий); `ruleset/` — системные справочники RU/EN.
- `catalog/<directory>/` — отдельный JSON для каждого будущего утверждённого объекта.
- `examples/` — валидные образцы всех категорий, исключённые из публикации.
- `scripts/bofa_catalog.py` — локальная проверка и сборка; `dist/` — результат сборки.

Категории (`kind`): `weapon`, `armor`, `gear`, `tool`, `consumable`, `creature`, `spell`, `action`, `class_action`, `species_action`, `effect`, `resource`, `species`, `class`, `background`, `feat`, `recipe`, `enchantment`. Оружие, доспехи, снаряжение и инструменты — четыре отдельные категории раздела «Снаряжение»; способности классов и видов — самостоятельные объекты; прогрессия класса, подкласса, вида и подвида хранится независимо в `data.progression`.

## Добавление и изменение объектов

Создайте `catalog/<kind>/<slug>.json` по схеме категории и образцу из `examples/`. ID вида `bofa:<kind>:<slug>` постоянен и уникален, RU/EN обязательны. Ссылки на другие объекты указываются через ID. Для обновления сохраняйте ID и увеличивайте целую `version`; версию пакета отражайте в `manifest.json` и `CHANGELOG.md`. Не помещайте проверочные объекты в `catalog/`.

## Проверка и сборка

Однострочные команды PowerShell:

```powershell
python scripts/bofa_catalog.py validate
python scripts/check_jsonschema.py
python -m unittest discover -s tests
python scripts/bofa_catalog.py build
python scripts/bofa_catalog.py verify-release
```

Для стандартной проверки Draft 2020-12 предварительно установите зависимость одной командой `python -m pip install -r requirements-validation.txt`. CI и workflow публикации выполняют эту проверку обязательно; встроенная проверка `bofa_catalog.py` работает без внешних зависимостей.

При сборке следующей версии предыдущий проверенный выпуск сохраняется в `dist/backups/` (последние пять копий). Для локального восстановления: `python scripts/bofa_catalog.py restore --version 0.1.0`.

Готовые файлы: `dist/manifest.json` и `dist/bofa-<group>-<version>-<hash>.zip`. Пакет `foundation` содержит правила и схемы; пакеты категорий создаются при наличии утверждённых объектов. Сверяйте SHA-256 и размеры с манифестом перед публикацией. После утверждения данных запустите вручную workflow `Publish BofA package release` с версией из `manifest.json`. Сайт загружает весь набор пакетов и активирует новую локальную версию после полного успешного импорта.
