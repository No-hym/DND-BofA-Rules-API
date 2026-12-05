"""Tests for the D&D BofA catalog validator and builder."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bofa_catalog  # noqa: E402


def _write(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def _weapon(identifier: str, **overrides):
    value = {
        "id": f"weapon.{identifier}",
        "name": {"ru": "x", "en": "x"},
        "source": "test",
        "category": "simple",
        "weapon_type": "melee",
        "weapon_group": "swords",
        "damage": [{"dice_count": 1, "dice_sides": 8, "damage_type": "slashing"}],
        "properties": [],
        "hands_required": 1,
        "weight": 1,
    }
    value.update(overrides)
    return value


class CatalogTests(unittest.TestCase):
    def test_validate_empty_repository(self):
        manifest, catalog = bofa_catalog.validate()
        self.assertEqual(manifest["format_version"], 6)
        self.assertEqual(manifest["ruleset"], "bofa")
        self.assertEqual(manifest["languages"], ["ru", "en"])
        self.assertEqual(len(catalog), 0)

    def test_build_and_verify_release(self):
        result = bofa_catalog.build()
        self.assertTrue(result.exists())
        release = bofa_catalog.verify_release(ROOT / "dist" / "manifest.json")
        self.assertIn("foundation", release["packages"])
        self.assertEqual(release["object_count"], 0)
        self.assertEqual(release["catalog_ids"], [])

    def test_unknown_rarity_rejected(self):
        path = ROOT / "catalog" / "weapons" / "bad-rarity.json"
        _write(path, _weapon("bad-rarity", rarity="mythic"))
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_missing_reference_rejected(self):
        path = ROOT / "catalog" / "weapons" / "missing-ref.json"
        _write(path, _weapon("missing-ref", base_weapon_id="weapon.nonexistent"))
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_feature_owner_must_exist(self):
        path = ROOT / "catalog" / "features" / "bad-owner.json"
        _write(path, {
            "id": "feature.bad-owner",
            "name": {"ru": "x", "en": "x"},
            "source": "test",
            "owner_type": "class",
            "owner_id": "class.nonexistent",
            "feature_type": "passive",
        })
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()

    def test_two_handed_weapon_requires_two_hands(self):
        path = ROOT / "catalog" / "weapons" / "bad-hands.json"
        _write(path, _weapon("bad-hands", properties=["two_handed"], hands_required=1))
        try:
            with self.assertRaises(bofa_catalog.CatalogError):
                bofa_catalog.validate()
        finally:
            path.unlink()


if __name__ == "__main__":
    unittest.main()
