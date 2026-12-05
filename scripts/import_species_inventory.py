#!/usr/bin/env python3
"""Build a research index from the supplied species master list.

This is an inventory, not playable species/lineage mechanics. Re-run after
editing research/DND_SPECIES_MASTER_LIST.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research" / "DND_SPECIES_MASTER_LIST.md"
DEST = ROOT / "research" / "species_inventory.json"


def section(text: str, start: str, end: str) -> str:
    return text.split(start, 1)[1].split(end, 1)[0]


def rows(text: str):
    for line in text.splitlines():
        if line.startswith("|") and not line.startswith("|---"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if not cells[0].startswith(("Русское", "Название", "№", "Вид", "Игровая запись", "Метка")):
                yield cells


def names(cell: str):
    first, second = [part.strip() for part in cell.split("/", 1)]
    return first, second


def slug(english: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", english.lower()).strip("_")


text = SOURCE.read_text(encoding="utf-8")
entries: dict[str, dict] = {}


def add(ru: str, en: str, source: str, category: str, *, key: str | None = None,
        note: str | None = None, variants: str | None = None):
    key = key or slug(en)
    entry = entries.setdefault(key, {"id": key, "name": {"ru": ru, "en": en},
                                     "category": category, "appearances": []})
    appearance = {"source": source}
    if note and note != "—":
        appearance["note"] = note
    if variants and variants != "—":
        appearance["variants_note"] = variants
    entry["appearances"].append(appearance)
    return entry


for ru_en, current, older in rows(section(text, "## 2. Основные виды", "## 3.")):
    ru, en = names(ru_en)
    add(ru, en, "PHB 2024", "core", note=older, variants=current)

for ru_en, variants, source in rows(section(text, "## 3. Player's Handbook", "## 4.")):
    ru, en = names(ru_en)
    add(ru, en, "PHB 2014", "legacy", note=source, variants=variants)

for number, ru_en, older, family in rows(section(text, "## 4. Mordenkainen", "## 5.")):
    ru, en = names(ru_en)
    entry = add(ru, en, "MPMM 2022", "multiverse", note=older, variants=family)
    if family.startswith(("Elf", "Gnome", "Dwarf", "Genasi", "Gith", "Goblinoid")):
        entry["family"] = family.split(",", 1)[0].split(";", 1)[0]

for ru_en, source, variants in rows(section(text, "## 5. Дополнительные", "## 6.")):
    ru, en = names(ru_en)
    add(ru, en, source, "additional", variants=variants)

for ru_en, note in rows(section(text, "### 8.1.", "### 8.2.")):
    en, ru = names(ru_en)
    add(ru, en, "EFA 2025", "eberron", note=note)

for ru_en, note in rows(section(text, "### 8.2.", "### 8.3.")):
    en, ru = names(ru_en)
    add(ru, en, "Lorwyn: First Light 2025", "lorwyn", key="lorwyn_" + slug(en), note=note)

for line in section(text, "### 8.3.", "### 8.4.").splitlines():
    match = re.match(r"- ([^/]+) / ([^—]+) — (.+)", line)
    if match:
        en, ru, note = match.groups()
        add(ru.strip(), en.strip(), "Ravenloft: The Horrors Within 2026", "ravenloft", note=note)

for line in section(text, "### 8.4.", "### 8.5.").splitlines():
    match = re.match(r"- ([^/]+) / ([^—]+) — (.+)", line)
    if match:
        en, ru, note = match.groups()
        add(ru.strip(), en.strip(), "D&D Beyond Drops 2026", "digital", note=note)

for ru_en, status in rows(section(text, "### 8.5.", "## 9.")):
    en, ru = names(ru_en)
    add(ru, en, "D&D: World of Warcraft Gameplay Expansion 2026", "crossover",
        key="wow_" + slug(en), note=status)


def group(kind: str, source: str, options: list[str], *, level: int | None = None):
    value = {"kind": kind, "source": source, "options": options}
    if level is not None:
        value["character_level"] = level
    return value


variant_groups = {
    "aasimar": [group("trait_option", "PHB 2024", ["Heavenly Wings", "Inner Radiance", "Necrotic Shroud"], level=3),
                group("subrace", "VGM 2016", ["Protector", "Scourge", "Fallen"])],
    "dragonborn": [group("ancestry", "PHB 2024", ["Black", "Blue", "Brass", "Bronze", "Copper", "Gold", "Green", "Red", "Silver", "White"]),
                   group("race_version", "FTD 2021", ["Chromatic", "Metallic", "Gem"]),
                   group("race_variant", "EGtW 2020", ["Draconblood", "Ravenite"])],
    "dwarf": [group("legacy_subrace", "PHB 2014", ["Hill", "Mountain"]), group("legacy_subrace", "ERftLW 2019", ["Mark of Warding"])],
    "elf": [group("lineage", "PHB 2024", ["Drow", "High Elf", "Wood Elf"]),
            group("legacy_variant", "EGtW 2020", ["Pallid Elf"]),
            group("legacy_subrace", "ERftLW 2019", ["Mark of Shadow"]),
            group("legacy_cultural_variant", "WGtE 2018", ["Aereni High Elf", "Aereni Wood Elf", "Valenar High Elf", "Valenar Wood Elf"])],
    "gnome": [group("lineage", "PHB 2024", ["Forest Gnome", "Rock Gnome"]), group("legacy_subrace", "ERftLW 2019", ["Mark of Scribing"])],
    "goliath": [group("ancestry", "PHB 2024", ["Cloud", "Fire", "Frost", "Hill", "Stone", "Storm"])],
    "halfling": [group("legacy_subrace", "PHB 2014", ["Lightfoot", "Stout"]),
                 group("legacy_subrace", "SCAG 2015", ["Ghostwise"]), group("legacy_subrace", "EGtW 2020", ["Lotusden"]),
                 group("legacy_subrace", "ERftLW 2019", ["Mark of Healing", "Mark of Hospitality"])],
    "human": [group("legacy_variant", "PHB 2014", ["Variant Human"]),
              group("legacy_dragonmark", "ERftLW 2019", ["Mark of Finding", "Mark of Handling", "Mark of Making", "Mark of Passage", "Mark of Sentinel"])],
    "half_elf": [group("legacy_heritage", "SCAG 2015", ["High Elf", "Wood Elf", "Drow", "Aquatic Elf"]),
                 group("legacy_dragonmark", "ERftLW 2019", ["Mark of Detection", "Mark of Storm"])],
    "half_orc": [group("legacy_dragonmark", "ERftLW 2019", ["Mark of Finding"])],
    "tiefling": [group("fiendish_legacy", "PHB 2024", ["Abyssal", "Chthonic", "Infernal"]),
                 group("legacy_trait_variant", "SCAG 2015", ["Feral", "Devil's Tongue", "Hellfire", "Winged"]),
                 group("legacy_subrace", "MToF 2018", ["Asmodeus", "Baalzebul", "Dispater", "Fierna", "Glasya", "Levistus", "Mammon", "Mephistopheles", "Zariel"])],
    "eladrin": [group("season_option", "MPMM 2022", ["Autumn", "Winter", "Spring", "Summer"])],
    "kobold": [group("trait_option", "MPMM 2022", ["Craftiness", "Defiance", "Draconic Sorcery"])],
    "shifter": [group("shifting_option", "EFA 2025", ["Beasthide", "Longtooth", "Swiftstride", "Wildhunt"])],
    "simic_hybrid": [group("enhancement", "GGR 2018", ["Manta Glide", "Nimble Climber", "Underwater Adaptation"], level=1),
                     group("enhancement", "GGR 2018", ["Grappling Appendages", "Carapace", "Acid Spit"], level=5)],
    "lorwyn_lorwyn_shadowmoor_elf": [group("lineage", "Lorwyn: First Light 2025", ["Lorwyn Elf", "Shadowmoor Elf"])],
}

for key, groups in variant_groups.items():
    if key not in entries:
        raise ValueError(f"Variant owner absent: {key}")
    entries[key]["variant_groups"] = groups

for key, family in {
    "astral_elf": "Elf", "sea_elf": "Elf", "shadar_kai": "Elf",
    "air_genasi": "Genasi", "earth_genasi": "Genasi",
    "fire_genasi": "Genasi", "water_genasi": "Genasi",
    "githyanki": "Gith", "githzerai": "Gith",
}.items():
    entries[key]["family"] = family

result = {
    "status": "research_inventory",
    "source_document": "research/DND_SPECIES_MASTER_LIST.md",
    "scope": "Species from sections 2–5 and 8, variant groups from section 6, and legacy dragonmarks from section 7; full mechanics require primary-source verification.",
    "entries": sorted(entries.values(), key=lambda item: item["id"]),
    "legacy_dragonmarks_2019": [
        {"name": {"ru": ru, "en": en}, "species": [part.strip() for part in species.split(" или ")]}
        for name, species in rows(section(text, "## 7. Драконьи метки", "## 8."))
        for ru, en in [names(name)]
    ],
}
DEST.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {len(entries)} inventory entries to {DEST.relative_to(ROOT)}")
