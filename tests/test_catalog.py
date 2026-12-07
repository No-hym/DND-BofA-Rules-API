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
    def test_background_catalog_matches_supplied_index(self):
        backgrounds = [json.loads(path.read_text(encoding="utf-8"))
                       for path in (ROOT / "catalog" / "backgrounds").glob("*.json")]
        self.assertEqual(len(backgrounds), 133)
        self.assertEqual(len({background["id"] for background in backgrounds}), 133)
        self.assertEqual(sum(background["edition"] == 2024 for background in backgrounds), 77)
        self.assertEqual(sum(background["edition"] == 2014 for background in backgrounds), 56)
        self.assertTrue(all(background["summary_ru"] and background["source_url"]
                            and background["feat_rule_ru"] for background in backgrounds))
        self.assertTrue(all(background["ability_score_any"] or
                            len(background["ability_score_options"]) == 3
                            for background in backgrounds))

    def test_feat_catalog_matches_supplied_index(self):
        feats = [json.loads(path.read_text(encoding="utf-8"))
                 for path in (ROOT / "catalog" / "feats").glob("*.json")]
        self.assertEqual(len(feats), 269)
        self.assertEqual(len({feat["id"] for feat in feats}), 269)
        self.assertEqual(len({feat["name"]["en"].casefold() for feat in feats}), 269)
        self.assertEqual({category: sum(feat["source_category"] == category for feat in feats)
                          for category in {feat["source_category"] for feat in feats}},
                         {"origin": 35, "racial": 17, "general": 144,
                          "epic_boon": 32, "fighting_style": 15,
                          "dragonmark": 13, "dark_gift": 9, "planar_pact": 4})
        self.assertTrue(all(feat["catalog_summary_ru"] and feat["source_url"]
                            and feat["catalog_source"]
                            and feat["automation_mode"] == "manual" for feat in feats))

    def test_species_research_inventory(self):
        inventory = json.loads((ROOT / "research" / "species_inventory.json").read_text(encoding="utf-8"))
        entries = inventory["entries"]
        by_id = {entry["id"]: entry for entry in entries}
        self.assertEqual(len(entries), 91)
        self.assertEqual(len(by_id), len(entries))
        self.assertEqual(inventory["status"], "research_inventory")
        self.assertEqual(sum(entry["category"] == "core" for entry in entries), 10)
        self.assertEqual(sum(entry["category"] == "crossover" for entry in entries), 17)
        self.assertEqual(len(inventory["legacy_dragonmarks_2019"]), 12)
        self.assertEqual(len(by_id["dragonborn"]["variant_groups"][0]["options"]), 10)
        self.assertEqual(by_id["deep_gnome"]["family"], "Gnome")
        self.assertEqual(len(by_id["tiefling"]["variant_groups"][2]["options"]), 9)

    def test_class_and_subclass_levels_have_feature_links(self):
        subclasses = {}
        for file in (ROOT / "catalog" / "subclasses").glob("*.json"):
            subclass = json.loads(file.read_text(encoding="utf-8"))
            subclasses[subclass["id"]] = subclass
            for row in subclass["progression"]:
                self.assertTrue(row.get("feature_grants"), f"{file.name}: level {row['class_level']}")
        for file in (ROOT / "catalog" / "classes").glob("*.json"):
            character_class = json.loads(file.read_text(encoding="utf-8"))
            self.assertTrue(character_class.get("subclass_ids"), file.name)
            for level in (row["class_level"] for row in subclasses[
                    character_class["subclass_ids"][0]]["progression"]):
                row = character_class["progression"][level - 1]
                self.assertIn(f"feature.{file.stem}_subclass_level_{level}",
                              row.get("feature_grants", []))

    def test_validate_catalog(self):
        manifest, catalog = bofa_catalog.validate()
        self.assertEqual(manifest["format_version"], 6)
        self.assertEqual(manifest["ruleset"], "bofa")
        self.assertEqual(manifest["languages"], ["ru", "en"])
        self.assertGreaterEqual(len(catalog), 13 + 137)
        self.assertEqual(sum(kind == "classes" for kind, _ in catalog), 13)
        self.assertEqual(sum(kind == "subclasses" for kind, _ in catalog), 137)

    def test_build_and_verify_release(self):
        result = bofa_catalog.build()
        self.assertTrue(result.exists())
        release = bofa_catalog.verify_release(ROOT / "dist" / "manifest.json")
        self.assertIn("foundation", release["packages"])
        self.assertEqual(release["object_count"], len(bofa_catalog.catalog_files()))
        self.assertIn("class.fighter", release["catalog_ids"])
        self.assertIn("feature.circle_dreams_balm_of_the_summer_court", release["catalog_ids"])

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
