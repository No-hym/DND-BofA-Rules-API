"""Tests for the BofA catalog validator and builder."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bofa_catalog  # noqa: E402

KIND_BY_DIR = bofa_catalog.KINDS
DIR_BY_KIND = {kind: directory for directory, kind in KIND_BY_DIR.items()}


def _write(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def _gear(identifier: str, **data):
    return {
        "id": f"bofa:gear:{identifier}", "version": 1, "kind": "gear",
        "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
        "references": [],
        "data": {"category": "other", "level": 0, "rarity": "common", "price": None,
                 "weight": 0, **data},
    }


class CatalogTests(unittest.TestCase):
    def test_validate_repository(self):
        manifest, catalog = bofa_catalog.validate()
        self.assertEqual(manifest["format_version"], 4)
        self.assertEqual(manifest["ruleset"], "bofa")
        self.assertEqual(manifest["languages"], ["ru", "en"])
        self.assertEqual(len(catalog), len(bofa_catalog.catalog_files()))
        self.assertGreater(len(catalog), 0)

    def test_examples_match_schema(self):
        for example in sorted((ROOT / "examples").glob("*-example.json")):
            kind = example.stem.split("-example")[0]
            directory = DIR_BY_KIND[kind]
            schema_path = ROOT / "schemas" / directory / f"{kind}.schema.json"
            value = bofa_catalog.read_json(example)
            bofa_catalog.matches(value, bofa_catalog.read_json(schema_path), schema_path, example.name)

    def test_build_and_verify_release(self):
        result = bofa_catalog.build()
        self.assertTrue(result.exists())
        release = bofa_catalog.verify_release(ROOT / "dist" / "manifest.json")
        _, catalog = bofa_catalog.validate()
        self.assertEqual(release["object_count"], len(catalog))
        self.assertIn("foundation", release["packages"])
        self.assertEqual(len(release["catalog_ids"]), len(catalog))

    def test_unknown_rarity_rejected(self):
        path = ROOT / "catalog" / "gear" / "bad-rarity.json"
        _write(path, _gear("bad-rarity", rarity="unique"))
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_unknown_weapon_category_rejected(self):
        path = ROOT / "catalog" / "weapons" / "bad-category.json"
        _write(path, {
            "id": "bofa:weapon:bad-category", "version": 1, "kind": "weapon",
            "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
            "references": [],
            "data": {"category": "exotic", "kind": "blades", "level": 0,
                     "rarity": "common", "price": None, "weight": 1,
                     "attacks": [{"type": "action", "cost": 1}]},
        })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_duplicate_id_rejected(self):
        paths = [ROOT / "catalog" / "gear" / f"dup-{i}.json" for i in ("a", "b")]
        for path in paths:
            _write(path, _gear("dup"))
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            for path in paths:
                path.unlink()

    def test_missing_reference_rejected(self):
        path = ROOT / "catalog" / "gear" / "missing-ref.json"
        _write(path, _gear("missing-ref",
                           compatible_consumable_ids=["bofa:consumable:nonexistent"]))
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_ammunition_without_ammunition_id_rejected(self):
        path = ROOT / "catalog" / "weapons" / "bad-ammunition.json"
        _write(path, {
            "id": "bofa:weapon:bad-ammunition", "version": 1, "kind": "weapon",
            "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
            "references": [],
            "data": {"category": "simple_ranged", "family": "ranged",
                     "properties": ["ammunition", "range"], "mastery": "slow",
                     "range": {"normal": 24, "long": 96},
                     "level": 0, "rarity": "common", "price": None, "weight": 1,
                     "attacks": [{"type": "action", "cost": 1}]},
        })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_unknown_mastery_rejected(self):
        path = ROOT / "catalog" / "weapons" / "bad-mastery.json"
        _write(path, {
            "id": "bofa:weapon:bad-mastery", "version": 1, "kind": "weapon",
            "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
            "references": [],
            "data": {"category": "simple_melee", "family": "blades",
                     "properties": [], "mastery": "dance",
                     "level": 0, "rarity": "common", "price": None, "weight": 1,
                     "attacks": [{"type": "action", "cost": 1}]},
        })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_class_action_with_unknown_owner_rejected(self):
        path = ROOT / "catalog" / "class_actions" / "bad-owner.json"
        _write(path, {
            "id": "bofa:class_action:bad-owner", "version": 1, "kind": "class_action",
            "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
            "references": [],
            "data": {"class_id": "bofa:class:nonexistent", "level": 1},
        })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_spell_without_availability_rejected(self):
        path = ROOT / "catalog" / "spells" / "bad-availability.json"
        _write(path, {
            "id": "bofa:spell:bad-availability", "version": 1, "kind": "spell",
            "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
            "references": [],
            "data": {"level": 0, "school": "evocation", "type": "damage",
                     "short_description": {"ru": "x", "en": "x"},
                     "action": {"type": "action", "cost": 1}},
        })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_subclass_progression_before_unlock_rejected(self):
        path = ROOT / "catalog" / "classes" / "bad-subclass.json"
        _write(path, {
            "id": "bofa:class:bad-subclass", "version": 1, "kind": "class",
            "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
            "references": [],
            "data": {
                "category": "martial",
                "progression": [{"level": level} for level in range(1, 21)],
                "subclasses": [{
                    "slug": "early", "name": {"ru": "x", "en": "x"},
                    "description": {"ru": "x", "en": "x"},
                    "level": 3,
                    "progression": [{"level": 2}],
                }],
            },
        })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()


if __name__ == "__main__":
    unittest.main()
