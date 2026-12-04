#!/usr/bin/env python3
"""One-off migration: class and species features become standalone action objects.

Class features (base, per-level, subclass) are moved to ``catalog/class_actions`` with
kind ``class_action``; species features (base, progression, subspecies) are moved to
``catalog/species_actions`` with kind ``species_action``. The owning class/species keeps
``feature_ids`` and no longer stores the feature inline.

The script is kept as the reproducible record of the migration.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "catalog"

CLASS_DIR = CATALOG / "class_actions"
SPECIES_DIR = CATALOG / "species_actions"


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def payload(feature: dict) -> dict:
    return {key: item for key, item in feature.items() if key not in ("name", "description")}


def action_object(kind: str, identifier: str, feature: dict, data: dict) -> dict:
    return {
        "id": identifier,
        "version": 1,
        "kind": kind,
        "name": feature["name"],
        "description": feature["description"],
        "references": [],
        "data": data,
    }


def collect(features, kind, prefix, base_data, level, directory):
    ids = []
    for number, feature in enumerate(features or [], start=1):
        identifier = f"bofa:{kind}:{prefix}-{number}"
        data = {**base_data, "level": level, **payload(feature)}
        write(directory / f"{identifier.split(':', 2)[2]}.json",
              action_object(kind, identifier, feature, data))
        ids.append(identifier)
    return ids


def migrate_class(path: Path):
    value = read(path)
    data = value["data"]
    slug = value["id"].rsplit(":", 1)[-1]
    class_id = value["id"]

    base_ids = collect(data.get("features"), "class_action", f"{slug}-base",
                       {"class_id": class_id}, 1, CLASS_DIR)
    data.pop("features", None)
    if base_ids:
        data["feature_ids"] = base_ids

    for entry in data["progression"]:
        ids = collect(entry.get("features"), "class_action", f"{slug}-level-{entry['level']}",
                      {"class_id": class_id}, entry["level"], CLASS_DIR)
        entry.pop("features", None)
        if ids:
            entry["feature_ids"] = ids

    for sub in data.get("subclasses", []):
        sub_slug = sub["slug"]
        unlock = sub.get("level", 1)
        sub_ids = collect(
            sub.get("features"), "class_action", f"{slug}-{sub_slug}-base",
            {"class_id": class_id, "subclass_slug": sub_slug}, unlock, CLASS_DIR)
        sub.pop("features", None)
        if sub_ids:
            sub["feature_ids"] = sub_ids
        for entry in sub["progression"]:
            ids = collect(
                entry.get("features"), "class_action",
                f"{slug}-{sub_slug}-level-{entry['level']}",
                {"class_id": class_id, "subclass_slug": sub_slug},
                entry["level"], CLASS_DIR)
            entry.pop("features", None)
            if ids:
                entry["feature_ids"] = ids

    write(path, value)


def migrate_species(path: Path):
    value = read(path)
    data = value["data"]
    slug = value["id"].rsplit(":", 1)[-1]
    species_id = value["id"]

    base_ids = collect(data.get("features"), "species_action", f"{slug}-base",
                       {"species_id": species_id}, 1, SPECIES_DIR)
    data.pop("features", None)
    if base_ids:
        data["feature_ids"] = base_ids

    for entry in data.get("progression", []):
        ids = collect(entry.get("features"), "species_action",
                      f"{slug}-development-level-{entry['level']}",
                      {"species_id": species_id}, entry["level"], SPECIES_DIR)
        entry.pop("features", None)
        if ids:
            entry["feature_ids"] = ids

    for sub in data.get("subspecies", []):
        sub_slug = sub["slug"]
        sub_ids = collect(
            sub.get("features"), "species_action",
            f"{slug}-subspecies-{sub_slug}-base",
            {"species_id": species_id, "subspecies_slug": sub_slug}, 1, SPECIES_DIR)
        sub.pop("features", None)
        if sub_ids:
            sub["feature_ids"] = sub_ids
        for entry in sub.get("progression", []):
            ids = collect(
                entry.get("features"), "species_action",
                f"{slug}-subspecies-{sub_slug}-level-{entry['level']}",
                {"species_id": species_id, "subspecies_slug": sub_slug},
                entry["level"], SPECIES_DIR)
            entry.pop("features", None)
            if ids:
                entry["feature_ids"] = ids

    write(path, value)


def main():
    for path in sorted((CATALOG / "classes").glob("*.json")):
        migrate_class(path)
    for path in sorted((CATALOG / "species").glob("*.json")):
        migrate_species(path)
    print(f"class actions: {len(list(CLASS_DIR.glob('*.json')))}")
    print(f"species actions: {len(list(SPECIES_DIR.glob('*.json')))}")


if __name__ == "__main__":
    main()
