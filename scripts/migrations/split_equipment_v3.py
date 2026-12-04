#!/usr/bin/env python3
"""One-off migration from format_version 2 to 3.

Performs the approved contract split of the former ``equipment`` kind:

* weapons  -> kind ``weapon``  (``category`` = simple/martial x melee/ranged,
  ``kind`` = blades/axes/bludgeons/polearms/ranged/thrown/magical/unarmed)
* armor and shields -> kind ``armor`` (``category`` = light/medium/heavy/shield)
* general gear -> kind ``gear`` (``category`` = container/material/accessory/jewelry/focus/other)
* tools -> kind ``tool`` (no objects existed at migration time)

It also renames the per-entity progression arrays to a single ``progression`` key
(class, subclass, species, subspecies) and rewrites class weapon proficiencies to the
new four weapon categories.

The script is kept as the reproducible record of the migration; it is not part of the
validation or build pipeline and is not re-runnable once ``catalog/equipment`` is gone.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "catalog"

WEAPONS = {
    # slug: (category, kind)
    "club": ("simple_melee", "bludgeons"),
    "dagger": ("simple_melee", "blades"),
    "handaxe": ("simple_melee", "axes"),
    "javelin": ("simple_melee", "thrown"),
    "mace": ("simple_melee", "bludgeons"),
    "quarterstaff": ("simple_melee", "polearms"),
    "spear": ("simple_melee", "polearms"),
    "dart": ("simple_ranged", "thrown"),
    "light-crossbow": ("simple_ranged", "ranged"),
    "shortbow": ("simple_ranged", "ranged"),
    "battleaxe": ("martial_melee", "axes"),
    "flail": ("martial_melee", "bludgeons"),
    "greataxe": ("martial_melee", "axes"),
    "greatsword": ("martial_melee", "blades"),
    "halberd": ("martial_melee", "polearms"),
    "longsword": ("martial_melee", "blades"),
    "maul": ("martial_melee", "bludgeons"),
    "morningstar": ("martial_melee", "bludgeons"),
    "pike": ("martial_melee", "polearms"),
    "rapier": ("martial_melee", "blades"),
    "scimitar": ("martial_melee", "blades"),
    "shortsword": ("martial_melee", "blades"),
    "warhammer": ("martial_melee", "bludgeons"),
    "longbow": ("martial_ranged", "ranged"),
    "flame-tongue": ("martial_melee", "blades"),
    "plus-1-longsword": ("martial_melee", "blades"),
    "holy-avenger": ("martial_melee", "blades"),
    "vorpal-sword": ("martial_melee", "blades"),
    "staff-of-fire": ("simple_melee", "magical"),
    "rod-of-lordly-might": ("simple_melee", "magical"),
}

ARMOR = {
    "leather-armor": "light",
    "chain-shirt": "medium",
    "plate-armor": "heavy",
    "plus-1-plate": "heavy",
    "shield": "shield",
    "plus-1-shield": "shield",
}

GEAR = {
    "backpack": "container",
    "bag-of-holding": "container",
    "herb": "material",
    "iron-ingot": "material",
    "parchment": "material",
    "wood": "material",
    "helmet": "accessory",
    "cloak": "accessory",
    "cloak-of-elvenkind": "accessory",
    "cloak-of-protection": "accessory",
    "gloves": "accessory",
    "gauntlets-of-ogre-power": "accessory",
    "pants": "accessory",
    "boots": "accessory",
    "boots-of-elvenkind": "accessory",
    "belt-of-giant-strength": "accessory",
    "amulet": "jewelry",
    "amulet-of-health": "jewelry",
    "ring": "jewelry",
    "ring-of-fire-resistance": "jewelry",
    "ring-of-invisibility": "jewelry",
    "ring-of-mind-shielding": "jewelry",
    "ring-of-protection": "jewelry",
    "ring-of-regeneration": "jewelry",
    "ring-of-the-warrior": "jewelry",
    "wand-of-magic-missiles": "focus",
}

DIRECTORY = {"weapon": "weapons", "armor": "armor", "gear": "gear", "tool": "tools"}

# Classes that are proficient with axes in the old taxonomy are the martial classes.
# Every class is proficient with simple weapons; martial classes also get martial weapons.
MARTIAL_CLASSES = {"barbarian", "fighter", "paladin", "ranger"}
WEAPON_CATEGORIES = ("simple_melee", "simple_ranged", "martial_melee", "martial_ranged")
GRIPS = ("one_handed", "two_handed")


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    source = CATALOG / "equipment"
    id_map = {}
    for file in sorted(source.glob("*.json")):
        value = read(file)
        slug = file.stem
        data = value["data"]
        if slug in WEAPONS:
            category, kind = WEAPONS[slug]
            new_kind = "weapon"
            new_data = {
                "category": category,
                "family": kind,
                **{key: item for key, item in data.items()
                   if key not in ("category", "weapon_category")},
            }
        elif slug in ARMOR:
            new_kind = "armor"
            new_data = {
                "category": ARMOR[slug],
                **{key: item for key, item in data.items()
                   if key not in ("category", "armor_category")},
            }
        elif slug in GEAR:
            new_kind = "gear"
            new_data = {
                "category": GEAR[slug],
                **{key: item for key, item in data.items() if key != "category"},
            }
        else:
            raise SystemExit(f"unmapped equipment object: {slug}")

        old_id = value["id"]
        new_id = f"bofa:{new_kind}:{slug}"
        id_map[old_id] = new_id
        value["id"] = new_id
        value["kind"] = new_kind
        value["data"] = new_data
        write(CATALOG / DIRECTORY[new_kind] / f"{slug}.json", value)

    # Rewrite every reference to a migrated equipment object.
    for file in sorted(CATALOG.rglob("*.json")):
        text = file.read_text(encoding="utf-8")
        replaced = text
        for old, new in id_map.items():
            replaced = replaced.replace(old, new)
        if replaced != text:
            file.write_text(replaced, encoding="utf-8")

    shutil.rmtree(source)

    # One unified ``progression`` key for every entity that levels up.
    for file in sorted((CATALOG / "classes").glob("*.json")):
        value = read(file)
        data = value["data"]
        data["progression"] = data.pop("levels")
        for sub in data.get("subclasses", []):
            sub["progression"] = sub.pop("levels")
        write(file, value)
    for file in sorted((CATALOG / "species").glob("*.json")):
        value = read(file)
        data = value["data"]
        if "development" in data:
            data["progression"] = data.pop("development")
        write(file, value)

    # Rewrite class weapon proficiencies to the four weapon categories x grip.
    for file in sorted((CATALOG / "classes").glob("*.json")):
        value = read(file)
        data = value["data"]
        slug = value["id"].rsplit(":", 1)[-1]
        proficiencies = data.get("proficiencies", [])
        weapon_slots = [i for i, item in enumerate(proficiencies) if item.get("type") == "weapon"]
        if not weapon_slots:
            continue
        categories = WEAPON_CATEGORIES if slug in MARTIAL_CLASSES else WEAPON_CATEGORIES[:2]
        weapons = [{"type": "weapon", "category": category, "grip": grip}
                   for category in categories for grip in GRIPS]
        rest = [item for item in proficiencies if item.get("type") != "weapon"]
        position = weapon_slots[0]
        data["proficiencies"] = rest[:position] + weapons + rest[position:]
        write(file, value)

    print(f"migrated {len(id_map)} equipment object(s)")


if __name__ == "__main__":
    main()
