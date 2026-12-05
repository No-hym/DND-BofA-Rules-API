# D&D — единый реестр игровых рас, видов и подвидов

**Этап 1:** инвентаризация контента для будущего API. **Базовые правила:** D&D 2024 (5.5e). **Источники:** D&D 2014 (5e), официальные книги и цифровые дополнения Wizards of the Coast до 05.12.2026. JSON и окончательные идентификаторы пока не создаются. Полные блоки механик и прогрессии будут заполняться на следующем этапе.

## 1. Принципы объединения

- Основной вид — актуальная официальная версия; если вид обновлён в 2024 или позднее, именно её используем по умолчанию.
- Старые полноценные версии, отличающиеся механиками, сохраняем как отдельные версии, не суммируем их способности с новой версией.
- Подвид (Subrace), происхождение (Ancestry/Lineage/Legacy), вариант расы (Variant) и выбор внутри способности (Trait Option) — разные понятия. В реестре отмечаем их отдельно.
- Если бывший подвид стал самостоятельным видом (например, Duergar в 2022), сохраняем связь с родственным семейством для поиска и UI, но используем полный самостоятельный блок правил.
- При использовании старого вида в правилах 2024 игнорируются его расовые прибавки к характеристикам; применяются прибавки от предыстории. Старые языки и владения документируем в исходной версии, а применение языков отдельно проверяем по правилам создания персонажа 2024. Не удаляем автоматически все владения и необычные свойства.
- Источник и редакция обязательны. Культурные названия без иной механики — псевдонимы, а не новые игровые виды.
- Опциональные варианты, характерные для сеттингов, и официальные кроссоверы не выдаём за универсальные обязательные правила.
- Уровни получения относятся к общему **уровню персонажа**, если в источнике не сказано иначе. Не придумываем расовые улучшения на пустых уровнях.
- В текстах будущих карточек — самостоятельные формулировки механик, без копирования книжных описаний. Перед публичным использованием текстов и данных следует проверить права/лицензию: не весь официальный контент входит в SRD.

## 2. Основные виды: Player's Handbook, 2024

| Русское / английское название | Официальные варианты 2024 | Дополнительные версии и разновидности для разбора |
|---|---|---|
| Аасимар / Aasimar | Celestial Revelation: Heavenly Wings, Inner Radiance, Necrotic Shroud (выбор при получении способности, не подвид) | Protector, Scourge, Fallen (VGM); Aasimar (MPMM); пример в DMG 2014 |
| Драконорождённый / Dragonborn | Draconic Ancestry: Black, Blue, Brass, Bronze, Copper, Gold, Green, Red, Silver, White | PHB 2014; Chromatic, Metallic, Gem (FTD); Draconblood, Ravenite (EGtW) |
| Дварф / Dwarf | В PHB 2024 нет механических подвидов | Hill, Mountain (PHB 2014); Duergar (SCAG, MToF, MPMM); Mark of Warding (ERftLW) |
| Эльф / Elf | Drow, High Elf, Wood Elf (Elven Lineage) | PHB 2014; Eladrin, Sea Elf, Shadar-kai, Pallid Elf, Astral Elf; Mark of Shadow; культурные варианты Wayfinder |
| Гном / Gnome | Forest Gnome, Rock Gnome (Gnomish Lineage) | PHB 2014; Deep Gnome/Svirfneblin (EEPC, SCAG, MToF, MPMM); Mark of Scribing |
| Голиаф / Goliath | Cloud, Fire, Frost, Hill, Stone, Storm Giant (Giant Ancestry) | EEPC, VGM, EGtW, MPMM |
| Полурослик / Halfling | В PHB 2024 нет механических подвидов | Lightfoot, Stout (PHB 2014); Ghostwise (SCAG), Lotusden (EGtW); Mark of Healing, Mark of Hospitality (ERftLW) |
| Человек / Human | Нет механического подвида; выбор навыка и черты происхождения | Обычный и Variant Human (PHB 2014); пять вариантов меток ERftLW, включая Finding |
| Орк / Orc | Нет механического подвида | VGM, ERftLW, EGtW, MPMM |
| Тифлинг / Tiefling | Abyssal, Chthonic, Infernal (Fiendish Legacy) | PHB 2014; варианты SCAG; девять инфернальных наследий MToF |

Источник: [PHB 2024 — официальный обзор десяти видов](https://www.dndbeyond.com/posts/1783-the-10-species-in-the-2024-players-handbook), [Character Origins — Basic Rules 2024](https://www.dndbeyond.com/sources/dnd/br-2024/character-origins). В бесплатных правилах доступны девять видов; аасимар есть в полном PHB.

## 3. Player's Handbook, 2014 — виды без отдельного преемника в PHB 2024

| Название | Варианты | Базовая версия для отдельной карточки |
|---|---|---|
| Полуэльф / Half-Elf | Standard; High/Wood/Drow/Aquatic heritage (SCAG); Mark of Detection и Mark of Storm (ERftLW) | PHB 2014, с отдельной проверкой связи с Khoravar 2025 |
| Полуорк / Half-Orc | Standard; Mark of Finding (ERftLW) | PHB 2014 |

PHB 2014 также содержит Dragonborn, Dwarf, Elf, Gnome, Halfling, Human, Tiefling, учтённые в разделе 2. Не считаем их повторно как самостоятельные виды.

## 4. Mordenkainen Presents: Monsters of the Multiverse, 2022 (MPMM)

Сборник содержит 33 самостоятельных записи. Из них Aasimar, Goliath и Orc обновлены в PHB 2024, а Changeling и Shifter — в Eberron 2025. Остальные служат отправной точкой, пока не найдено более новое официальное издание. Таблица фиксирует все 33 записи, в том числе бывшие подвиды.

| № | Вид | Ранние версии/источники (при наличии) | Семейство / механические варианты |
|---:|---|---|---|
| 1 | Ааракокра / Aarakocra | EEPC 2015, EGtW 2020 | — |
| 2 | Аасимар / Aasimar | VGM 2016, EGtW 2020 | см. раздел 2 |
| 3 | Дженази воздуха / Air Genasi | EEPC 2015, EGtW 2020 | Genasi |
| 4 | Багбир / Bugbear | VGM 2016, ERftLW 2019, EGtW 2020 | Goblinoid (семейство) |
| 5 | Кентавр / Centaur | GGR 2018, MOoT 2020 | — |
| 6 | Подменыш / Changeling | WGtE 2018, ERftLW 2019 | обновление EFA 2025 |
| 7 | Глубинный гном / Deep Gnome | EEPC 2015, SCAG 2015, MToF 2018 | Gnome, самостоятельный вид MPMM |
| 8 | Дуэргар / Duergar | SCAG 2015, MToF 2018 | Dwarf, самостоятельный вид MPMM |
| 9 | Дженази земли / Earth Genasi | EEPC 2015, EGtW 2020 | Genasi |
| 10 | Эладрин / Eladrin | DMG 2014 (пример), MToF 2018 | Elf; Autumn, Winter, Spring, Summer |
| 11 | Фея / Fairy | WBtW 2021 | — |
| 12 | Фирболг / Firbolg | VGM 2016, EGtW 2020 | — |
| 13 | Дженази огня / Fire Genasi | EEPC 2015, EGtW 2020 | Genasi |
| 14 | Гитьянки / Githyanki | MToF 2018 | Gith |
| 15 | Гитцерай / Githzerai | MToF 2018 | Gith |
| 16 | Гоблин / Goblin | VGM 2016, GGR 2018, ERftLW 2019, EGtW 2020 | Goblinoid |
| 17 | Голиаф / Goliath | EEPC 2015, VGM 2016, EGtW 2020 | см. раздел 2 |
| 18 | Харенгон / Harengon | WBtW 2021 | — |
| 19 | Хобгоблин / Hobgoblin | VGM 2016, ERftLW 2019, EGtW 2020 | Goblinoid |
| 20 | Кенку / Kenku | VGM 2016, EGtW 2020 | — |
| 21 | Кобольд / Kobold | VGM 2016 | Kobold Legacy: Craftiness, Defiance, Draconic Sorcery (выбор способности) |
| 22 | Людоящер / Lizardfolk | VGM 2016 | — |
| 23 | Минотавр / Minotaur | GGR 2018, MOoT 2020 | — |
| 24 | Орк / Orc | VGM 2016, ERftLW 2019, EGtW 2020 | см. раздел 2 |
| 25 | Сатир / Satyr | MOoT 2020 | — |
| 26 | Морской эльф / Sea Elf | MToF 2018 | Elf, самостоятельный вид |
| 27 | Шадар-кай / Shadar-kai | MToF 2018 | Elf, самостоятельный вид |
| 28 | Шифтер / Shifter | WGtE 2018, ERftLW 2019 | Beasthide, Longtooth, Swiftstride, Wildhunt; обновление EFA 2025 |
| 29 | Табакси / Tabaxi | VGM 2016, EGtW 2020 | — |
| 30 | Тортл / Tortle | The Tortle Package 2017, EGtW 2020 | — |
| 31 | Тритон / Triton | VGM 2016, MOoT 2020 | — |
| 32 | Дженази воды / Water Genasi | EEPC 2015, EGtW 2020 | Genasi |
| 33 | Юань-ти / Yuan-ti | Yuan-ti Pureblood, VGM 2016 | старое название и механики отдельной версии |

Источник: [официальный каталог D&D Beyond](https://www.dndbeyond.com/species), [оглавление и FAQ MPMM](https://www.dndbeyond.com/posts/1201-faq-for-mordenkainen-presents-monsters-of-the-multiverse).

## 5. Дополнительные самостоятельные виды и происхождения до 2024

Ниже только дополнительные записи, не вошедшие в разделы 2–4. Дата и исходный источник относятся к опубликованной игровой версии, а не к дате появления в сеттинге.

| Название | Источник, год | Варианты / примечание |
|---|---|---|
| Автогном / Autognome | Spelljammer: Adventures in Space, 2022 | самостоятельный вид, Construct |
| Астральный эльф / Astral Elf | Spelljammer: Adventures in Space, 2022 | самостоятельный вид семейства Elf |
| Гифф / Giff | Spelljammer: Adventures in Space, 2022 | — |
| Хадози / Hadozee | Spelljammer: Adventures in Space, 2022 | применить официальную errata |
| Плазмоид / Plasmoid | Spelljammer: Adventures in Space, 2022 | Ooze |
| Три-крин / Thri-kreen | Spelljammer: Adventures in Space, 2022 | Monstrosity |
| Кендер / Kender | Dragonlance: Shadow of the Dragon Queen, 2022 | — |
| Совлин / Owlin | Strixhaven: A Curriculum of Chaos, 2021 | — |
| Дампир / Dhampir | Van Richten's Guide to Ravenloft, 2021 | Lineage; обновлён в 2026 |
| Хексблад / Hexblood | Van Richten's Guide to Ravenloft, 2021 | Lineage; обновлён в 2026 |
| Возрождённый / Reborn | Van Richten's Guide to Ravenloft, 2021 | Lineage; обновлён в 2026 |
| Леонин / Leonin | Mythic Odysseys of Theros, 2020 | — |
| Калаштар / Kalashtar | Wayfinder's Guide to Eberron 2018; Eberron: Rising from the Last War, 2019 | обновлён в 2025 |
| Кованый / Warforged | Wayfinder's Guide to Eberron 2018; Eberron: Rising from the Last War, 2019 | обновлён в 2025; ранние варианты Juggernaut, Envoy, Skirmisher — архив раннего WGtE |
| Вердан / Verdan | Acquisitions Incorporated, 2019 | изменение размера на уровне 5 |
| Локсодон / Loxodon | Guildmasters' Guide to Ravnica, 2018 | — |
| Симический гибрид / Simic Hybrid | Guildmasters' Guide to Ravnica, 2018 | Animal Enhancement, выбор улучшений на 1 и 5 уровнях |
| Ведалкен / Vedalken | Guildmasters' Guide to Ravnica, 2018 | — |
| Локата / Locathah | Locathah Rising, 2019 | официальное цифровое благотворительное дополнение |
| Грунг / Grung | One Grung Above, 2017 | официальное цифровое благотворительное дополнение; ограничения AL проверять отдельно |
| Пользовательское происхождение / Custom Lineage | Tasha's Cauldron of Everything, 2020 | опциональная замена расового блока; не биологическая раса и не универсальный конструктор подвидов |

Источник: [D&D Beyond Species](https://www.dndbeyond.com/species); [официальный список источников Adventurers League 2021](https://media.wizards.com/2021/dnd/downloads/DDAL_PlayersGuidev11_0.pdf). Custom Lineage не смешивать с обычным Human.

## 6. Подвиды, наследия и варианты: подробный индекс

### 6.1. Аасимары

| Вариант | Источник | Категория |
|---|---|---|
| Aasimar (пример) | Dungeon Master's Guide, 2014, гл. 9 | пример создания расы |
| Protector Aasimar (защитник) | Volo's Guide to Monsters, 2016 | подраса |
| Scourge Aasimar (каратель) | VGM 2016 | подраса |
| Fallen Aasimar (падший) | VGM 2016 | подраса |
| Heavenly Wings / Небесные крылья; Inner Radiance / Внутреннее сияние; Necrotic Shroud / Некротический покров | PHB 2024 (аналогичные формы в MPMM 2022) | выбор формы на 3-м уровне, не три одновременно |

### 6.2. Драконорождённые

| Вариант | Источник | Категория |
|---|---|---|
| Чёрный / Black; синий / Blue; зелёный / Green; красный / Red; белый / White | PHB 2014, PHB 2024; FTD 2021 (Chromatic) | хроматические предки |
| Латунный / Brass; бронзовый / Bronze; медный / Copper; золотой / Gold; серебряный / Silver | PHB 2014, PHB 2024; FTD 2021 (Metallic) | металлические предки |
| Аметистовый / Amethyst; хрустальный / Crystal; изумрудный / Emerald; сапфировый / Sapphire; топазовый / Topaz | Fizban's Treasury of Dragons, 2021 (Gem Dragonborn) | отдельный вариант расы с пятью предками |
| Draconblood / Драконокровный | Explorer's Guide to Wildemount, 2020 | вариант Dragonborn 2014 |
| Ravenite / Равенит | EGtW 2020 | вариант Dragonborn 2014 |

FTD даёт три самостоятельных версии (Chromatic, Metallic, Gem), а не просто расширяет список цветов PHB. Нельзя автоматически дать драконорождённому 2024 бонусные способности FTD одновременно со всеми его базовыми способностями. [Официальное сравнение FTD](https://www.dndbeyond.com/posts/1084-how-the-metallic-dragonborn-in-fizbans-treasury-of).

### 6.3. Дварфы

- Hill Dwarf / холмовой (PHB 2014); Gold Dwarf — название в Forgotten Realms.
- Mountain Dwarf / горный (PHB 2014); Shield Dwarf — название в Forgotten Realms.
- Duergar / дуэргар, серый дварф (SCAG 2015, MToF 2018; самостоятельный вид MPMM 2022).
- Mark of Warding / метка охраны (ERftLW 2019) — подраса старой версии; в EFA 2025 метка относится к чертам.

### 6.4. Эльфы

- High Elf / высший эльф (PHB 2014, PHB 2024); Sun Elf, Moon Elf — культурные разновидности.
- Wood Elf / лесной эльф (PHB 2014, PHB 2024).
- Drow / дроу, тёмный эльф (PHB 2014, PHB 2024).
- Eladrin / эладрин (DMG 2014, MToF 2018, MPMM 2022): четыре сезонных состояния — осень, зима, весна, лето. Учитывать правила смены сезона, а не создавать четыре независимых вида.
- Sea Elf / морской эльф (MToF 2018, MPMM 2022).
- Shadar-kai / шадар-кай (MToF 2018, MPMM 2022).
- Pallid Elf / бледный эльф (EGtW 2020).
- Astral Elf / астральный эльф (Spelljammer 2022).
- Mark of Shadow / метка тени (ERftLW 2019).
- Aereni High Elf, Aereni Wood Elf, Valenar High Elf, Valenar Wood Elf (Wayfinder's Guide to Eberron, 2018, с. 73): культурные варианты высокой/лесной подрасы с заменой оружейной подготовки; сохранить в архиве старых механик, сверить окончательную версию WGtE.
- Lorwyn Elf, Shadowmoor Elf (Lorwyn: First Light 2025) — наследия отдельного сеттингового варианта, см. раздел 8.

### 6.5. Гномы, голиафы, полурослики

| Семейство | Варианты и источник |
|---|---|
| Gnome | Forest Gnome / лесной, Rock Gnome / скальный (PHB 2014, PHB 2024); Deep Gnome / глубинный, Svirfneblin (EEPC, SCAG, MToF, MPMM); Mark of Scribing (ERftLW) |
| Goliath | Cloud's Jaunt / облачный; Fire's Burn / огненный; Frost's Chill / морозный; Hill's Tumble / холмовой; Stone's Endurance / каменный; Storm's Thunder / штормовой (PHB 2024, варианты Giant Ancestry) |
| Halfling | Lightfoot / легконогий, Stout / коренастый (PHB 2014); Ghostwise / призрачный (SCAG 2015); Lotusden / лотосовый (EGtW 2020); Mark of Healing, Mark of Hospitality (ERftLW 2019) |

### 6.6. Люди, полуэльфы, полуорки, орки

- Human, Variant Human (PHB 2014); Human (PHB 2024). Вариант человека 2014 нельзя механически складывать с человеком 2024.
- Half-Elf (PHB 2014). Варианты SCAG 2015: происхождение от высшего эльфа (Sun/Moon; выбор наследуемой особенности), лесного (несколько альтернативных особенностей), дроу и водного эльфа. Это варианты замены Skill Versatility; при разборе отдельно перечислить все допустимые замены и их условия.
- Half-Orc (PHB 2014), вариант Mark of Finding (ERftLW 2019).
- Orc (VGM 2016), Orc of Eberron (ERftLW 2019), Orc of Exandria (EGtW 2020), Orc (MPMM 2022), Orc (PHB 2024). Отличающиеся комплекты способностей хранить по версии, а не добавлять к Orc 2024.

### 6.7. Тифлинги

| Вариант | Источник | Категория |
|---|---|---|
| Infernal / инфернальный, Abyssal / абиссальный, Chthonic / хтонический | PHB 2024 | Fiendish Legacy |
| Tiefling / базовый | PHB 2014 | старая раса |
| Feral / одичалый (вариант характеристик); Devil's Tongue / язык дьявола; Hellfire / адское пламя; Winged / крылатый | SCAG 2015 | варианты расовых признаков; последние три заменяют один и тот же признак |
| Asmodeus / Асмодей | MToF 2018 | инфернальная подраса |
| Baalzebul / Баалзебул | MToF 2018 | инфернальная подраса |
| Dispater / Диспатер | MToF 2018 | инфернальная подраса |
| Fierna / Фиерна | MToF 2018 | инфернальная подраса |
| Glasya / Гласия | MToF 2018 | инфернальная подраса |
| Levistus / Левистус | MToF 2018 | инфернальная подраса |
| Mammon / Маммон | MToF 2018 | инфернальная подраса |
| Mephistopheles / Мефистофель | MToF 2018 | инфернальная подраса |
| Zariel / Зариэль | MToF 2018 | инфернальная подраса |

Asmodeus из MToF близок к базовому тифлингу 2014, проверить механическое совпадение перед созданием отдельной записи. Варианты SCAG и MToF не переносить на новый PHB 2024 путём суммирования эффектов. [Оглавление MToF](https://www.dndbeyond.com/sources/dnd/mtof), [оглавление SCAG](https://www.dndbeyond.com/sources/dnd/scag).

### 6.8. Дженази, гиты, шифтеры и иные виды с обязательными вариантами

| Семейство | Варианты | Источник |
|---|---|---|
| Genasi / Дженази | Air / воздух, Earth / земля, Fire / огонь, Water / вода | EEPC 2015 (подрасы), MPMM 2022 (четыре самостоятельных вида) |
| Gith / Гиты | Githyanki / гитьянки, Githzerai / гитцерай | MToF 2018 (подрасы), MPMM 2022 (самостоятельные виды) |
| Shifter / Шифтер | Beasthide / зверошкурый, Longtooth / длинноклыкий, Swiftstride / быстроногий, Wildhunt / дикий охотник | WGtE 2018, ERftLW 2019 (подрасы), MPMM 2022, EFA 2025 (варианты превращения) |
| Kobold / Кобольд | Craftiness, Defiance, Draconic Sorcery | MPMM 2022 (опции Kobold Legacy, не подрасы) |
| Simic Hybrid / Симический гибрид | Manta Glide, Nimble Climber, Underwater Adaptation (с уровня 1); Grappling Appendages, Carapace, Acid Spit (добавляются в список с уровня 5) | GGR 2018; выбор Animal Enhancement |
| Custom Lineage / Пользовательское происхождение | размер Small или Medium, выбор тёмного зрения или навыка, черта и другие предусмотренные признаки | TCE 2020; специальная схема создания |

Все перечисленные выборы получить собственными блоками с количеством допустимых опций, условиями выбора и смены.

## 7. Драконьи метки Эберрона: ERftLW 2019 (редакция 2014)

| Метка / английское название | Исходная привязка в 2019 |
|---|---|
| Обнаружения / Mark of Detection | Half-Elf |
| Поиска / Mark of Finding | Half-Orc или Human |
| Обращения / Mark of Handling | Human |
| Исцеления / Mark of Healing | Halfling |
| Гостеприимства / Mark of Hospitality | Halfling |
| Создания / Mark of Making | Human |
| Перемещения / Mark of Passage | Human |
| Письма / Mark of Scribing | Gnome |
| Стража / Mark of Sentinel | Human |
| Тени / Mark of Shadow | Elf |
| Бури / Mark of Storm | Half-Elf |
| Охраны / Mark of Warding | Dwarf |

Aberrant Dragonmark — черта, не подраса. В Eberron: Forge of the Artificer (2025) драконьи метки реализованы через отдельные черты и предыстории, доступны независимо от вида. Старая версия остаётся архивным расовым вариантом; новую описывать в каталоге черт. Не выдавать обе сразу.

Источники: [ERftLW — глава 1](https://www.dndbeyond.com/sources/dnd/erftlw); [errata ERftLW](https://www.dndbeyond.com/sources/dnd/sae/eberron-rising-from-the-last-war); [официальное объяснение меток EFA](https://www.dndbeyond.com/posts/2017-how-eberron-forge-of-the-artificer-reimagines).

## 8. Дополнения к редакции 2024 (2025–2026)

### 8.1. Eberron: Forge of the Artificer, 2025

| Вид | Связь с ранними версиями |
|---|---|
| Changeling / Подменыш | ERftLW 2019, MPMM 2022 |
| Kalashtar / Калаштар | ERftLW 2019 |
| Khoravar / Хоравар | самостоятельный вид Эберрона; родственен полуэльфу, не считать автоматической заменой всех Half-Elf |
| Shifter / Шифтер | ERftLW 2019, MPMM 2022; четыре варианта звериной формы |
| Warforged / Кованый | ERftLW 2019 |

Источник: [официальный обзор пяти видов](https://www.dndbeyond.com/posts/2017-how-eberron-forge-of-the-artificer-reimagines).

### 8.2. Lorwyn: First Light, 2025 (официальное цифровое дополнение)

| Игровая запись | Пометка |
|---|---|
| Boggart / Боггарт | сеттинговая версия Goblin |
| Faerie / Фейри | сеттинговая версия Fairy |
| Flamekin / Пламяник | сеттинговая версия Fire Genasi |
| Kithkin / Киткин | сеттинговая версия Halfling |
| Lorwyn Changeling / Подменыш Лорвина | новый вариант с собственной механикой |
| Lorwyn-Shadowmoor Elf / Эльф Лорвина–Шэдоумура | два наследия Lorwyn Elf и Shadowmoor Elf |
| Rimekin / Инеевик | самостоятельная новая игровая запись |

Уточнять по полной книге все восемь адаптируемых ранее существовавших видов; не считать совет по отыгрышу новым набором статистики. Варианты Lorwyn/Shadowmoor для соответствующих записей могут менять способности; выбор происхождения документировать отдельно.

Источники: [официальный анонс с составом дополнения](https://www.dndbeyond.com/posts/2069-add-a-delightful-twist-to-forgotten-realms), [каталог](https://www.dndbeyond.com/species), [официальная тема реализации на D&D Beyond](https://www.dndbeyond.com/forums/d-d-beyond-general/release-issues-support/232520-lorwyn-first-light-issues-and-support-thread).

### 8.3. Ravenloft: The Horrors Within, 2026

- Dhampir / Дампир — новая версия.
- Hexblood / Хексблад — новая версия.
- Lupin / Люпин — новый самостоятельный вид.
- Reborn / Возрождённый — новая версия.

Старые Lineages VRGtR сохраняются отдельно. Не переносить правила замены расы из VRGtR на новые виды без проверки.

Источники: [официальный каталог](https://www.dndbeyond.com/species); [дата выхода](https://www.dndbeyond.com/posts/2039-d-d-release-dates-for-emea-region-in-2026).

### 8.4. D&D Beyond Drops, 2026

- Duskling / Сумеречник — сентябрь 2026; Inner Magic даёт выбор эффектов.
- Bariaur / Бариаур — ноябрь 2026.

Это официальный цифровой подписочный контент, не UA. Источники: [September Drop](https://www.dndbeyond.com/posts/2242-d-d-beyonds-september-drop-magic-expanded-and), [November Drop](https://www.dndbeyond.com/posts/2282-d-d-beyonds-november-drop-champions-of-ysgard).

### 8.5. D&D: World of Warcraft Gameplay Expansion, 2026 — отдельный официальный кроссовер

Включён в реестр периферийного контента, не смешивается с классическим D&D при выборе стандартной кампании. В официальном каталоге находятся следующие записи:

| Вид | Статус |
|---|---|
| Dracthyr / Драктир | вид Азерота |
| Draenei / Дреней | вид Азерота |
| Dwarf / Дворф Азерота | сеттинговый вариант |
| Earthen / Земельник | вид Азерота |
| Elf / Эльф Азерота | сеттинговый вариант |
| Forsaken / Отрёкшийся | вид Азерота |
| Gnome / Гном Азерота | сеттинговая запись, отдельная проверка по книге |
| Goblin / Гоблин Азерота | сеттинговый вариант |
| Haranir / Харанир | вид Азерота |
| Human / Человек Азерота | сеттинговый вариант |
| Mechagnome / Мехагном | запись каталога, проверить связь с Gnome |
| Orc / Орк Азерота | сеттинговый вариант |
| Pandaren / Пандарен | вид Азерота |
| Tauren / Таурен | вид Азерота |
| Troll / Тролль | вид Азерота |
| Vulpera / Вульпера | вид Азерота |
| Worgen / Ворген | вид Азерота |

**Расхождение источников:** издатель указывает 16 видов в составе продукта, но каталог на дату проверки содержит обе записи Gnome и Mechagnome; оглавление книги содержит Gnome. Поэтому это 17 индексных названий, не утверждение о 17 независимых видах. Официальный обзор называет Night Elf, Blood Elf, High Elf, Nightborne и Void Elf; это кандидаты на варианты наследия, а не пять подтверждённых отдельных игровых записей. Необходимо проверить механические наследия (например, Elven, Tauren, Troll Lineage) и отношения Gnome/Mechagnome в первоисточнике до преобразования в API.

Источники: [официальная книга, глава 2](https://www.dndbeyond.com/sources/dnd/wow), [официальный обзор](https://www.dndbeyond.com/posts/2255-the-16-species-of-azeroth-come-to-d-d), [официальный каталог](https://www.dndbeyond.com/species), [страница издателя](https://marketplace.dndbeyond.com/expansions/D6051000).

## 9. Пограничные источники и исключения

- Dungeon Master's Guide (2014): примеры разработки Aasimar и Eladrin фиксируем как ранние официальные образцы, не как актуальные виды. Блоки создания NPC/монстров по расе сами по себе не являются игровыми расами персонажей.
- Wayfinder's Guide to Eberron (2018): официальное раннее цифровое издание с экспериментальными/пересматриваемыми механиками. Сохранять отдельно от окончательных ERftLW (2019) и EFA (2025). Архивные позиции: Envoy, Juggernaut, Skirmisher (Warforged); Aereni/Valenar (Elf); ранние версии меток, Changeling, Kalashtar и Shifter. Статус отдельных ранних редакций сверить.
- Hollow One из Explorer's Guide to Wildemount (2020) — сверхъестественный дар, не раса или подраса. Записать в будущий каталог даров.
- Blessed of Corellon из MToF — опциональная особенность эльфов, не подвид.
- Расовые черты из Xanathar's Guide to Everything относятся к каталогу черт, а не к новым расам.
- Plane Shift: Amonkhet, Dominaria, Innistrad, Ixalan, Kaladesh, Zendikar — отдельные экспериментальные материалы Magic: The Gathering без статуса полноценного официального продукта правил D&D. Не включаем в основной набор согласно стандарту; можно отдельно согласовать как дополнительные материалы.
- Unearthed Arcana, homebrew, сторонние партнерские материалы на D&D Beyond (Humblewood, Tal'Dorei Campaign Setting Reborn, Exploring Eberron, Frontiers of Eberron, Grim Hollow, прочие) исключаем. Наличие на платформе D&D Beyond не делает книгу изданием WotC.
- Боевые блоки монстров (например, гнолл, дриада или русалка) не включать как виды игрока, если нет опубликованной именно игровой версии.
- Не включать будущие, не вышедшие на дату среза книги.

## 10. Структура будущего описания каждой расы или вида

Каждый логический вид имеет один раздел/файл с его основным блоком и всеми связанными вариантами; архивные версии отделены заголовком и источниками. Если механики бывшего подвида стали самостоятельным видом, его блок самостоятельный, а связь с семейства — перекрёстная ссылка. Окончательное разбиение JSON решим по спецификации API.

### 10.1. Паспорт

- Русское название; английское название; категория (вид/раса/подвид/наследие/вариант/lineage); родительская сущность, если есть.
- Книга, год, редакция, глава/страница/ссылка; статус (актуальная, legacy, сеттинговая, архивная).
- Тип существа; размер/выбор размера; возраст/продолжительность жизни; скорости ходьбы, полёта, плавания, лазания, рытья; специальные чувства.
- Владения навыками, инструментами, оружием и доспехами; языки; исходные повышения характеристик (только для архивного 2014 и правила совместимости).
- Сопротивления, иммунитеты; признаки; получаемые заклинания; ресурсы; выборы; исключения.

### 10.2. Таблица прогрессии вида

Отдельная таблица 1–20 для каждого вида и версии, а также аналогичная таблица отличий каждого подвида. Пустые уровни обозначать «Нет новых видовых особенностей». Бонус мастерства — общий параметр персонажа, не бонус от вида.

| Уровень персонажа | БМ | Новые признаки | Улучшения / ресурсы / заклинания / выборы |
|---:|---:|---|---|
| 1 | +2 | Все стартовые признаки | Стартовые выборы и ресурсы |
| 2 | +2 | — | — |
| 3 | +2 | — | — |
| 4 | +2 | — | — |
| 5 | +3 | — | Проверить зависимости от БМ |
| 6 | +3 | — | — |
| 7 | +3 | — | — |
| 8 | +3 | — | — |
| 9 | +4 | — | Проверить зависимости от БМ |
| 10 | +4 | — | — |
| 11 | +4 | — | — |
| 12 | +4 | — | — |
| 13 | +5 | — | Проверить зависимости от БМ |
| 14 | +5 | — | — |
| 15 | +5 | — | — |
| 16 | +5 | — | — |
| 17 | +6 | — | Проверить зависимости от БМ |
| 18 | +6 | — | — |
| 19 | +6 | — | — |
| 20 | +6 | — | — |

Это **шаблон**, а не прогрессия конкретной расы. В следующем этапе заменить прочерки фактическими признаками. Включать также непрерывные формулы (например, +1 к максимуму хитов на каждый уровень) и изменения ресурсов по характеристике или БМ, а не ошибочно выдавать их за новую способность.

Проверочный пример: Dragonborn PHB 2024 получает стартовые признаки на 1-м, полёт на 5-м, увеличение костей дыхания на 5-м, 11-м и 17-м, а ресурс дыхания изменяется с БМ на 5-м, 9-м, 13-м и 17-м. Elf и Tiefling имеют наследственные заклинания, открывающиеся на 1-м, 3-м и 5-м уровнях. Это разные типы прогрессии.

### 10.3. Самостоятельный блок каждого признака и варианта

- Название RU/EN; тип; принадлежность; источник; уровень получения; требования.
- Описание для игрока своими словами.
- Активация (действие, бонусное действие, реакция, часть действия, пассивно, триггер), момент применения.
- Цели, количество, дистанция, область, видимость.
- Эффекты по отдельности, броски, кости, модификаторы, формулы СЛ, успех/провал, округление.
- Ресурс: название, максимум, стоимость, восстановление, альтернативы, совместное использование.
- Продолжительность, концентрация, досрочное прекращение.
- Масштабирование: общий уровень, БМ, характеристика, точные уровни.
- Связи: ссылки на существующие заклинания/черты/состояния, особенности их предоставления.
- Выборы: число вариантов, все допустимые варианты, взаимные ограничения и смена.
- Совместимость: что добавляет, что заменяет, ограничения, исходные правила и отдельно предлагаемые изменения.
- Неприменимые поля помечать «Не применяется», непроверенные данные — «Требует подтверждения».

## 11. Очередность дальнейшего заполнения

1. Десять видов PHB 2024 с их актуальными вариантами и архивными подрасами.
2. Полуэльф, полуорк, четыре дженази, два гита и остальные виды MPMM.
3. Все виды и варианты из сеттинговых книг 2014–2023.
4. Обновления Eberron 2025, Ravenloft 2026 и официальные цифровые дополнения.
5. Кроссоверы отдельной категорией, если включаются в продукт.
6. Проверка всех версий, механических вариантов, ресурсов, уровней и ссылок; затем преобразование в JSON после получения спецификации.

## 12. Сокращения и первоисточники

| Сокращение | Издание | Год |
|---|---|---:|
| PHB | Player's Handbook (редакции отдельно) | 2014 / 2024 |
| DMG | Dungeon Master's Guide | 2014 |
| EEPC | Elemental Evil Player's Companion | 2015 |
| SCAG | Sword Coast Adventurer's Guide | 2015 |
| VGM | Volo's Guide to Monsters | 2016 |
| MToF | Mordenkainen's Tome of Foes | 2018 |
| GGR | Guildmasters' Guide to Ravnica | 2018 |
| WGtE | Wayfinder's Guide to Eberron | 2018 |
| ERftLW | Eberron: Rising from the Last War | 2019 |
| EGtW | Explorer's Guide to Wildemount | 2020 |
| MOoT | Mythic Odysseys of Theros | 2020 |
| TCE | Tasha's Cauldron of Everything | 2020 |
| VRGtR | Van Richten's Guide to Ravenloft | 2021 |
| WBtW | The Wild Beyond the Witchlight | 2021 |
| FTD | Fizban's Treasury of Dragons | 2021 |
| MPMM | Mordenkainen Presents: Monsters of the Multiverse | 2022 |
| EFA | Eberron: Forge of the Artificer | 2025 |

Основные проверочные ссылки:
- [Официальный каталог всех доступных на D&D Beyond видов](https://www.dndbeyond.com/species) (содержит также сторонние товары, нужно фильтровать по издателю).
- [Создание персонажа 2024, включая совместимость старых видов](https://www.dndbeyond.com/sources/dnd/br-2024/creating-a-character).
- [Basic Rules 2024: Character Origins](https://www.dndbeyond.com/sources/dnd/br-2024/character-origins).
- [Десять видов PHB 2024](https://www.dndbeyond.com/posts/1783-the-10-species-in-the-2024-players-handbook).
- [SCAG](https://www.dndbeyond.com/sources/dnd/scag), [MToF](https://www.dndbeyond.com/sources/dnd/mtof), [EGtW](https://www.dndbeyond.com/sources/dnd/egtw).
- [EGtW: список новых вариантов в официальной теме реализации](https://www.dndbeyond.com/forums/d-d-beyond-general/release-issues-support/59558-support-thread-explorers-guide-to-wildemount).
- [D&D Beyond: Sage Advice & Errata](https://www.dndbeyond.com/sources/dnd/sae) — проверить исправления при разборе каждой книги.

## 13. Статус и вопросы для разработчиков

Реестр подготовлен как рабочий индекс. Полные правила закрытых книг и точные страницы каждого признака требуют дальнейшей сверки, поэтому здесь не заявлена окончательная полнота всех мелких вариантов, особенно новых сеттинговых изданий. Не путать опубликованный список с готовой базой механик.

- Согласовать, будут ли старые версии предлагаться игроку как выбираемые правила либо только архивироваться.
- Определить переключатели сеттингов: классические миры, Eberron, Ravenloft, Lorwyn, Azeroth, цифровые Drops.
- Решить судьбу раннего Wayfinder's и демонстрационных вариантов DMG.
- Сверить все варианты Lorwyn и Azeroth по полной книге (в каталоге и рекламных описаниях есть расхождения).
- Установить единую локализацию русских названий, сохраняя EN как ключ для сверки.
- Зафиксировать политику обработки старых языков и старых вариантов, заменяющих удалённые признаки, без неявной адаптации.

