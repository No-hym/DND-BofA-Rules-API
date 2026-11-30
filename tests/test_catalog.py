import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import bofa_catalog as catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = catalog.ROOT
        shutil.copytree(source / "schemas", self.root / "schemas")
        shutil.copytree(source / "ruleset", self.root / "ruleset")
        shutil.copy2(source / "manifest.json", self.root / "manifest.json")
        (self.root / "catalog" / "actions").mkdir(parents=True)
        self.patch = patch.object(catalog, "ROOT", self.root)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.action = json.loads((source / "examples/action-example.json").read_text(encoding="utf-8"))

    def save(self, object_, name="test.json"):
        (self.root / "catalog/actions" / name).write_text(
            json.dumps(object_, ensure_ascii=False), encoding="utf-8"
        )

    def test_valid_object_and_deterministic_packages(self):
        self.save(self.action)
        catalog.validate()
        first = catalog.build()
        manifest = json.loads(first.read_text(encoding="utf-8"))
        self.assertEqual(manifest["catalog_ids"], [self.action["id"]])
        self.assertEqual(manifest["object_count"], 1)
        hashes = {name: hashlib.sha256((self.root / "dist" / value["file"]).read_bytes()).hexdigest()
                  for name, value in manifest["packages"].items()}
        self.assertEqual(hashes, {name: value["sha256"] for name, value in manifest["packages"].items()})
        catalog.build()
        self.assertEqual(first.read_bytes(), catalog.build().read_bytes())
        self.assertEqual(hashes, {name: hashlib.sha256((self.root / "dist" / value["file"]).read_bytes()).hexdigest()
                                  for name, value in manifest["packages"].items()})

    def test_missing_reference_blocks_release(self):
        self.action["references"] = ["bofa:effect:missing"]
        self.save(self.action)
        with self.assertRaisesRegex(catalog.CatalogError, "missing dependency"):
            catalog.build()

    def test_wrong_kind_and_missing_translation_block_release(self):
        self.action["kind"] = "spell"
        self.save(self.action)
        with self.assertRaises(catalog.CatalogError):
            catalog.validate()
        self.action["kind"] = "action"
        del self.action["name"]["en"]
        self.save(self.action)
        with self.assertRaisesRegex(catalog.CatalogError, "missing en"):
            catalog.validate()

    def test_duplicate_json_key_blocks_release(self):
        (self.root / "catalog/actions/test.json").write_text(
            '{"id":"one","id":"two"}', encoding="utf-8"
        )
        with self.assertRaisesRegex(catalog.CatalogError, "duplicate JSON key"):
            catalog.validate()

    def test_sample_is_not_published(self):
        manifest = json.loads(catalog.build().read_text(encoding="utf-8"))
        self.assertEqual(manifest["object_count"], 0)
        self.assertEqual(set(manifest["packages"]), {"foundation"})

    def test_corrupt_package_is_detected(self):
        release_path = catalog.build()
        release = json.loads(release_path.read_text(encoding="utf-8"))
        self.assertEqual(catalog.verify_release(release_path)["ruleset"], "bofa")
        package = self.root / "dist" / release["packages"]["foundation"]["file"]
        package.write_bytes(package.read_bytes() + b"tampered")
        with self.assertRaisesRegex(catalog.CatalogError, "corrupt package"):
            catalog.verify_release(release_path)

    def test_failed_build_preserves_last_working_release(self):
        release_path = catalog.build()
        original = release_path.read_bytes()
        self.action["references"] = ["bofa:effect:missing"]
        self.save(self.action)
        with self.assertRaises(catalog.CatalogError):
            catalog.build()
        self.assertEqual(release_path.read_bytes(), original)
        catalog.verify_release(release_path)

    def test_large_category_is_sharded_without_splitting_objects(self):
        self.save(self.action, "first.json")
        second = dict(self.action, id="bofa:action:second-action")
        self.save(second, "second.json")
        limit = (self.root / "catalog/actions/first.json").stat().st_size + 2
        with patch.object(catalog, "MAX_PACKAGE_SOURCE_BYTES", limit):
            release_path = catalog.build()
        release = catalog.verify_release(release_path)
        self.assertEqual(set(release["packages"]), {"foundation", "actions-001", "actions-002"})
        self.assertEqual(release["object_count"], 2)

    def test_schema_typo_is_rejected_even_without_objects(self):
        file = self.root / "schemas/resources/resource.schema.json"
        schema = json.loads(file.read_text(encoding="utf-8"))
        schema["typo"] = True
        file.write_text(json.dumps(schema), encoding="utf-8")
        with self.assertRaisesRegex(catalog.CatalogError, "unsupported schema keyword"):
            catalog.validate()

    def test_area_target_requires_shape_and_dimensions(self):
        self.action["mechanics"]["target"] = {"mode": "area"}
        self.save(self.action)
        with self.assertRaisesRegex(catalog.CatalogError, "missing area_shape"):
            catalog.validate()
        self.action["mechanics"]["target"] = {
            "mode": "area", "area_shape": "sphere", "dimensions_m": [4]
        }
        self.save(self.action)
        catalog.validate()

    def test_cyclic_effect_execution_is_rejected(self):
        directory = self.root / "catalog/effects"
        directory.mkdir()
        for source, target in (("first", "second"), ("second", "first")):
            effect = dict(self.action, id=f"bofa:effect:{source}", kind="effect",
                          mechanics={"operations": [{"type": "start_concentration"}],
                                     "effect_ids": [f"bofa:effect:{target}"]})
            (directory / f"{source}.json").write_text(
                json.dumps(effect, ensure_ascii=False), encoding="utf-8"
            )
        with self.assertRaisesRegex(catalog.CatalogError, "cyclic execution dependency"):
            catalog.validate()

    def test_effect_operation_requires_payload(self):
        directory = self.root / "catalog/effects"
        directory.mkdir()
        effect = dict(self.action, id="bofa:effect:example", kind="effect",
                      mechanics={"operations": [{"type": "damage"}]})
        target = directory / "example.json"
        target.write_text(json.dumps(effect, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(catalog.CatalogError, "missing damage"):
            catalog.validate()
        effect["mechanics"]["operations"][0]["damage"] = [
            {"id": "base", "dice_count": 1, "dice_size": 4, "damage_type": "fire"}
        ]
        target.write_text(json.dumps(effect, ensure_ascii=False), encoding="utf-8")
        catalog.validate()

    def test_condition_reference_uses_approved_dictionary(self):
        directory = self.root / "catalog/effects"
        directory.mkdir()
        effect = dict(self.action, id="bofa:effect:test-condition", kind="effect",
                      mechanics={"operations": [{"type": "apply_condition", "condition_id": "blinded"}],
                                 "duration": {"unit": "rounds", "value": 2}})
        file = directory / "condition.json"
        file.write_text(json.dumps(effect, ensure_ascii=False), encoding="utf-8")
        catalog.validate()
        effect["mechanics"]["operations"][0]["condition_id"] = "not_approved"
        file.write_text(json.dumps(effect, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(catalog.CatalogError, "unknown condition"):
            catalog.validate()

    def test_version_backup_and_restore(self):
        first = catalog.build()
        original = first.read_bytes()
        manifest = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
        manifest["version"] = "0.1.1"
        (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        catalog.build()
        self.assertEqual(len(list((self.root / "dist/backups").iterdir())), 1)
        catalog.restore("0.1.0")
        self.assertEqual(first.read_bytes(), original)
        self.assertEqual(catalog.verify_release(first)["version"], "0.1.0")

    def test_only_five_previous_working_releases_are_retained(self):
        for patch_version in range(7):
            manifest = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
            manifest["version"] = f"0.1.{patch_version}"
            (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            catalog.build()
        backups = list((self.root / "dist/backups").iterdir())
        self.assertEqual(len(backups), 5)
        self.assertEqual(catalog.verify_release(self.root / "dist/manifest.json")["version"], "0.1.6")
        for backup in backups:
            catalog.verify_release(backup / "manifest.json")

    def test_weapon_reuses_one_action_with_multiple_damage_groups(self):
        self.action["mechanics"]["damage"] = [
            {"id": "base_damage", "dice_count": 1, "dice_size": 8,
             "damage_type": "slashing", "scaling_attribute": "strength"},
            {"id": "additional_fire", "dice_count": 1, "dice_size": 6,
             "damage_type": "fire"},
        ]
        self.save(self.action)
        directory = self.root / "catalog/equipment"
        directory.mkdir()
        weapon = dict(
            self.action, id="bofa:equipment:sample-weapon", kind="equipment",
            mechanics={"category": "weapon", "level": 1, "weight_kg": 1.0,
                       "price": None, "hands_required": 1,
                       "attack_action_id": self.action["id"]},
        )
        (directory / "weapon.json").write_text(json.dumps(weapon, ensure_ascii=False), encoding="utf-8")
        catalog.validate()
        weapon["mechanics"]["attack_action_id"] = "bofa:equipment:sample-weapon"
        (directory / "weapon.json").write_text(json.dumps(weapon, ensure_ascii=False), encoding="utf-8")
        with self.assertRaises(catalog.CatalogError):
            catalog.validate()

    def test_ammunition_replaces_only_existing_weapon_damage_group(self):
        self.action["mechanics"]["damage"] = [
            {"id": "base_damage", "dice_count": 1, "dice_size": 8, "damage_type": "piercing"}
        ]
        self.save(self.action)
        (self.root / "catalog/equipment").mkdir()
        weapon = dict(self.action, id="bofa:equipment:bow", kind="equipment",
                      mechanics={"category": "weapon", "level": 1, "weight_kg": 1,
                                 "price": None, "hands_required": 2,
                                 "attack_action_id": self.action["id"]})
        (self.root / "catalog/equipment/bow.json").write_text(
            json.dumps(weapon, ensure_ascii=False), encoding="utf-8"
        )
        (self.root / "catalog/consumables").mkdir()
        ammo = dict(self.action, id="bofa:consumable:test-arrow", kind="consumable",
                    mechanics={"category": "weapon", "level": 1, "weight_kg": 0.01,
                               "price": None, "compatible_ids": [weapon["id"]],
                               "damage_changes": [{"operation": "replace",
                                                   "replaces_group_id": "base_damage",
                                                   "group": {"id": "flaming", "dice_count": 1,
                                                             "dice_size": 8, "damage_type": "fire"}}]})
        file = self.root / "catalog/consumables/arrow.json"
        file.write_text(json.dumps(ammo, ensure_ascii=False), encoding="utf-8")
        catalog.validate()
        ammo["mechanics"]["damage_changes"][0]["replaces_group_id"] = "not_present"
        file.write_text(json.dumps(ammo, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(catalog.CatalogError, "missing damage group"):
            catalog.validate()
        ammo["mechanics"]["damage_changes"][0]["replaces_group_id"] = "base_damage"
        file.write_text(json.dumps(ammo, ensure_ascii=False), encoding="utf-8")
        weapon["mechanics"]["category"] = "armor"
        weapon["mechanics"]["base_ac"] = 10
        (self.root / "catalog/equipment/bow.json").write_text(
            json.dumps(weapon, ensure_ascii=False), encoding="utf-8"
        )
        with self.assertRaisesRegex(catalog.CatalogError, "must reference a weapon"):
            catalog.validate()

    def test_saving_throw_effect_reference_must_exist(self):
        self.action["mechanics"]["saving_throw"] = {
            "ability": "dexterity", "dc_base": 8,
            "on_success_effect_ids": ["bofa:effect:unknown"]
        }
        self.save(self.action)
        with self.assertRaisesRegex(catalog.CatalogError, "missing dependency"):
            catalog.validate()

    def test_all_seven_example_categories_form_one_valid_bundle(self):
        source = Path(__file__).resolve().parents[1] / "examples"
        category = {
            "equipment": "equipment", "consumable": "consumables", "creature": "creatures",
            "spell": "spells", "action": "actions", "effect": "effects", "resource": "resources",
        }
        for fixture in source.glob("*.json"):
            data = json.loads(fixture.read_text(encoding="utf-8"))
            folder = self.root / "catalog" / category[data["kind"]]
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fixture, folder / fixture.name)
        release = catalog.verify_release(catalog.build())
        self.assertEqual(release["object_count"], 7)
        self.assertEqual(len(release["packages"]), 8)

    def test_spell_upcast_requires_distinct_higher_slot_levels(self):
        self.save(self.action)
        directory = self.root / "catalog/spells"
        directory.mkdir()
        source = Path(__file__).resolve().parents[1] / "examples/spell-example.json"
        spell = json.loads(source.read_text(encoding="utf-8"))
        spell["mechanics"]["upcast"] = [{"slot_level": 2, "target_count": 2}]
        file = directory / "spell.json"
        file.write_text(json.dumps(spell, ensure_ascii=False), encoding="utf-8")
        catalog.validate()
        spell["mechanics"]["upcast"].append({"slot_level": 2, "projectile_count": 2})
        file.write_text(json.dumps(spell, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(catalog.CatalogError, "upcast slot levels"):
            catalog.validate()
        spell["mechanics"]["upcast"] = [
            {"slot_level": 2, "damage": [
                {"id": "not_in_base_action", "dice_count": 2, "dice_size": 6, "damage_type": "fire"}
            ]}
        ]
        file.write_text(json.dumps(spell, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(catalog.CatalogError, "upcast damage groups"):
            catalog.validate()

    def test_shared_requirements_validate_condition_and_equipment(self):
        self.action["mechanics"]["requirements"] = {
            "minimum_character_level": 1,
            "forbidden_condition_ids": ["unconscious"],
            "required_equipment_ids": ["bofa:equipment:missing"],
        }
        self.save(self.action)
        with self.assertRaisesRegex(catalog.CatalogError, "missing dependency"):
            catalog.validate()
        self.action["mechanics"]["requirements"]["required_equipment_ids"] = []
        self.save(self.action)
        catalog.validate()
        self.action["mechanics"]["requirements"]["forbidden_condition_ids"] = ["unapproved"]
        self.save(self.action)
        with self.assertRaisesRegex(catalog.CatalogError, "unknown condition requirement"):
            catalog.validate()

    def test_legacy_category_blocks_release(self):
        (self.root / "catalog/2014").mkdir()
        with self.assertRaisesRegex(catalog.CatalogError, "unexpected catalog category"):
            catalog.validate()


if __name__ == "__main__":
    unittest.main()
