#!/usr/bin/env python3
"""One-off migration that adds weapon properties, mastery and range (format 3).

Kept as the reproducible record of the change. Distances are in metres, matching
BOFA_RULES.md (5 ft = 1.5 m, 10 ft = 3 m).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEAPONS = ROOT / "catalog" / "weapons"

ARROW = "bofa:consumable:arrow"
BOLT = "bofa:consumable:crossbow-bolt"

# slug: (properties, mastery, range normal/long in metres, ammunition id)
RECORDS = {
    "battleaxe": (["versatile"], "topple", None, None),
    "club": (["light"], "slow", None, None),
    "dagger": (["finesse", "light", "thrown", "range"], "nick", (6, 18), None),
    "dart": (["finesse", "thrown", "range"], "vex", (6, 18), None),
    "flail": ([], "sap", None, None),
    "greataxe": (["heavy", "two_handed"], "cleave", None, None),
    "greatsword": (["heavy", "two_handed"], "graze", None, None),
    "halberd": (["heavy", "reach", "two_handed"], "cleave", None, None),
    "handaxe": (["light", "thrown", "range"], "vex", (6, 18), None),
    "javelin": (["thrown", "range"], "slow", (9, 36), None),
    "light-crossbow": (["ammunition", "loading", "range", "two_handed"], "slow",
                       (24, 96), BOLT),
    "longbow": (["ammunition", "heavy", "range", "two_handed"], "slow", (45, 180), ARROW),
    "longsword": (["versatile"], "sap", None, None),
    "mace": ([], "sap", None, None),
    "maul": (["heavy", "two_handed"], "topple", None, None),
    "morningstar": ([], "sap", None, None),
    "pike": (["heavy", "reach", "two_handed"], "push", None, None),
    "quarterstaff": (["versatile"], "topple", None, None),
    "rapier": (["finesse"], "vex", None, None),
    "scimitar": (["finesse", "light"], "nick", None, None),
    "shortbow": (["ammunition", "range", "two_handed"], "vex", (24, 96), ARROW),
    "shortsword": (["finesse", "light"], "vex", None, None),
    "spear": (["thrown", "range", "versatile"], "sap", (6, 18), None),
    "warhammer": (["versatile"], "push", None, None),
    "flame-tongue": (["versatile"], "sap", None, None),
    "holy-avenger": (["versatile"], "sap", None, None),
    "plus-1-longsword": (["versatile"], "sap", None, None),
    "vorpal-sword": (["heavy", "two_handed"], "graze", None, None),
    "staff-of-fire": (["versatile"], "topple", None, None),
    "rod-of-lordly-might": ([], "sap", None, None),
}


def main():
    for slug, (properties, mastery, distances, ammunition) in RECORDS.items():
        path = WEAPONS / f"{slug}.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        data = value["data"]
        rebuilt = {
            "category": data["category"],
            "family": data["family"],
            "properties": properties,
            "mastery": mastery,
        }
        if distances:
            rebuilt["range"] = {"normal": distances[0], "long": distances[1]}
        if ammunition:
            rebuilt["ammunition_id"] = ammunition
        if distances:
            # ``target.range`` is the maximum attack distance; the normal range threshold
            # for disadvantage lives in ``data.range``.
            for attack in data.get("attacks", []):
                target = attack.get("target", {})
                if target.get("range", 0) > 3:
                    target["range"] = distances[1]
        rebuilt.update({key: item for key, item in data.items()
                        if key not in ("category", "family")})
        value["data"] = rebuilt
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(f"updated {len(RECORDS)} weapon(s)")


if __name__ == "__main__":
    main()
