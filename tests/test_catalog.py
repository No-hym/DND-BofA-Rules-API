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


class CatalogTests(unittest.TestCase):
    def test_validate_repository(self):
        manifest, catalog = bofa_catalog.validate()
        self.assertEqual(manifest["format_version"], 2)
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
        path = ROOT / "catalog" / "equipment" / "bad-rarity.json"
        _write(path, {
            "id": "bofa:equipment:bad-rarity", "version": 1, "kind": "equipment",
            "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
            "references": [],
            "data": {"category": "item", "level": 0, "rarity": "unique", "price": None, "weight": 0},
        })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_duplicate_id_rejected(self):
        paths = [ROOT / "catalog" / "equipment" / f"dup-{i}.json" for i in ("a", "b")]
        for path in paths:
            _write(path, {
                "id": "bofa:equipment:dup", "version": 1, "kind": "equipment",
                "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
                "references": [],
                "data": {"category": "item", "level": 0, "rarity": "common", "price": None, "weight": 0},
            })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            for path in paths:
                path.unlink()

    def test_missing_reference_rejected(self):
        path = ROOT / "catalog" / "equipment" / "missing-ref.json"
        _write(path, {
            "id": "bofa:equipment:missing-ref", "version": 1, "kind": "equipment",
            "name": {"ru": "x", "en": "x"}, "description": {"ru": "x", "en": "x"},
            "references": [],
            "data": {
                "category": "weapon", "level": 0, "rarity": "common", "price": None, "weight": 1,
                "weapon_category": "blades",
                "attacks": [{"type": "action", "cost": 1}],
                "compatible_consumable_ids": ["bofa:consumable:nonexistent"],
            },
        })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()


if __name__ == "__main__":
    unittest.main()
