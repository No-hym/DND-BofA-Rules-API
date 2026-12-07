#!/usr/bin/env python3
"""Validate and build the data-only D&D BofA catalog. No network or server required."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Catalog directory -> singular object kind (the ID prefix is ``<kind>.<slug>``).
KINDS = {
    "weapons": "weapon",
    "armor": "armor",
    "classes": "class",
    "subclasses": "subclass",
    "species": "species",
    "lineages": "lineage",
    "species_actions": "species_action",
    "spells": "spell",
    "ammunition": "ammunition",
    "consumables": "consumable",
    "equipment": "equipment",
    "tools": "tool",
    "features": "feature",
    "actions": "action",
    "class_actions": "action",
    "effects": "effect",
    "resources": "resource",
    "feats": "feat",
    "backgrounds": "background",
    "spell_lists": "spell_list",
    "spellcasting_tables": "spellcasting_table",
}

# Item kinds referenced by equipment-related fields.
ITEM_KINDS = ("weapon", "armor", "ammunition", "consumable", "tool")

# Referenced ruleset tables with an ``entries`` array of ``{id, name, ...}``.
ENUM_TABLES = {
    "attributes", "damage_types", "rarities", "currencies", "creature_sizes",
    "senses", "spell_schools", "spell_types", "activation_types", "action_categories",
    "effect_types", "trigger_events", "requirement_types", "feature_types", "owner_types",
    "stacking_rules", "usage_methods", "consumable_types", "ammunition_types",
    "weapon_groups", "weapon_properties", "weapon_masteries", "duration_units",
    "area_shapes", "target_types", "proficiency_types", "lineage_types",
    "delivery_types", "automation_modes", "critical_behaviors", "spellcasting_systems",
    "caster_progressions", "preparation_modes", "recovery_triggers", "level_basis",
    "consumption_triggers", "conditions",
}

# ruleset/*.json tables with a dedicated, non-``entries`` shape.
POLICY_TABLES = {"experience_table", "proficiency_bonus", "multiclass_spell_slots"}

GLOBAL_MAX_LEVEL = 20
CLASS_MAX_LEVEL = 20

ZIP_DATE = (1980, 1, 1, 0, 0, 0)
MAX_PACKAGE_SOURCE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_RELEASE_BYTES = 512 * 1024 * 1024


class CatalogError(ValueError):
    pass


def read_json(path: Path):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise CatalogError(f"{path}: duplicate JSON key {key!r}")
            result[key] = value
        return result

    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise CatalogError(f"{path}: non-finite JSON number")
        return number

    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs,
                          parse_float=finite_float,
                          parse_constant=lambda v: (_ for _ in ()).throw(
                              CatalogError(f"{path}: invalid number {v}")))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise CatalogError(f"{path}: {exc}") from exc


# --------------------------------------------------------------------------- #
# Minimal JSON Schema evaluator (Draft 2020-12 subset used by this repository).
# --------------------------------------------------------------------------- #

SUPPORTED_KEYWORDS = {
    "$schema", "$id", "$defs", "title", "description", "$ref", "type", "enum", "const",
    "pattern", "minLength", "minimum", "maximum", "minItems", "maxItems", "required",
    "additionalProperties", "properties", "items", "uniqueItems", "allOf",
}

TYPE_TESTS = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: type(v) is int,
    "number": lambda v: type(v) in (int, float),
    "null": lambda v: v is None,
    "boolean": lambda v: type(v) is bool,
}

# The catalog object schemas are composed with ``allOf``.  Child schemas use
# ``additionalProperties: false`` for their own fields, while the shared base
# object contributes these fields through a $ref.  Keep the minimal inherited
# allow-list here so the lightweight validator handles that composition like a
# normal JSON Schema implementation.
COMMON_OBJECT_PROPERTIES = {
    "id", "name", "description", "short_description", "image", "icon",
    "tags", "is_homebrew", "is_active", "source",
}


def schema_ref(current: Path, reference: str):
    file_part, sep, pointer = reference.partition("#")
    target = (current.parent / file_part).resolve() if file_part else current.resolve()
    if not target.is_relative_to((ROOT / "schemas").resolve()):
        raise CatalogError(f"schema reference escapes schemas/: {reference}")
    schema = read_json(target)
    if sep and pointer:
        if not pointer.startswith("/"):
            raise CatalogError(f"invalid schema pointer: {reference}")
        for token in pointer[1:].split("/"):
            token = token.replace("~1", "/").replace("~0", "~")
            if not isinstance(schema, dict) or token not in schema:
                raise CatalogError(f"unresolved schema pointer: {reference}")
            schema = schema[token]
    return target, schema


def matches(value, schema, schema_path: Path, where: str) -> None:
    if not isinstance(schema, dict):
        raise CatalogError(f"{schema_path}: schema must be an object")
    unsupported = set(schema) - SUPPORTED_KEYWORDS
    if unsupported:
        raise CatalogError(f"{schema_path}: unsupported schema keyword(s): {sorted(unsupported)}")
    if "$ref" in schema:
        target, ref_schema = schema_ref(schema_path, schema["$ref"])
        matches(value, ref_schema, target, where)
    if "allOf" in schema:
        for child in schema["allOf"]:
            matches(value, child, schema_path, where)
    types = schema.get("type")
    if types:
        allowed = types if isinstance(types, list) else [types]
        if any(t not in TYPE_TESTS for t in allowed):
            raise CatalogError(f"{schema_path}: unsupported type")
        if not any(TYPE_TESTS[t](value) for t in allowed):
            raise CatalogError(f"{where}: expected {allowed}, got {type(value).__name__}")
    if "enum" in schema and value not in schema["enum"]:
        raise CatalogError(f"{where}: value is not in the allowed set")
    if "const" in schema and value != schema["const"]:
        raise CatalogError(f"{where}: expected {schema['const']!r}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            raise CatalogError(f"{where}: string is too short")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            raise CatalogError(f"{where}: string does not match {schema['pattern']!r}")
    if type(value) in (int, float) and value < schema.get("minimum", float("-inf")):
        raise CatalogError(f"{where}: number below minimum")
    if type(value) in (int, float) and value > schema.get("maximum", float("inf")):
        raise CatalogError(f"{where}: number above maximum")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                raise CatalogError(f"{where}: missing {key}")
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                matches(item, properties[key], schema_path, f"{where}.{key}")
            elif (schema.get("additionalProperties", True) is False and
                  key not in COMMON_OBJECT_PROPERTIES):
                raise CatalogError(f"{where}: unexpected property {key}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            raise CatalogError(f"{where}: too few items")
        if len(value) > schema.get("maxItems", float("inf")):
            raise CatalogError(f"{where}: too many items")
        if "items" in schema:
            for i, item in enumerate(value):
                matches(item, schema["items"], schema_path, f"{where}[{i}]")
        if schema.get("uniqueItems"):
            encoded = [json.dumps(item, sort_keys=True, ensure_ascii=False) for item in value]
            if len(set(encoded)) != len(encoded):
                raise CatalogError(f"{where}: duplicate array item")


def check_schema(schema, path: Path):
    if not isinstance(schema, dict):
        raise CatalogError(f"{path}: schema node must be an object")
    unknown = set(schema) - SUPPORTED_KEYWORDS
    if unknown:
        raise CatalogError(f"{path}: unsupported schema keyword(s): {sorted(unknown)}")
    if "$ref" in schema:
        schema_ref(path, schema["$ref"])
    for key in ("$defs", "properties"):
        for child in schema.get(key, {}).values():
            check_schema(child, path)
    for key in ("items",):
        if key in schema:
            check_schema(schema[key], path)
    for child in schema.get("allOf", []):
        check_schema(child, path)


# --------------------------------------------------------------------------- #
# Catalog discovery.
# --------------------------------------------------------------------------- #

def catalog_files():
    files = []
    root = ROOT / "catalog"
    if not root.exists():
        return files
    for entry in root.iterdir():
        if entry.is_symlink() or (entry.name not in KINDS and entry.name != ".gitkeep"):
            raise CatalogError(f"unexpected catalog category: {entry}")
    for directory in KINDS:
        path = ROOT / "catalog" / directory
        if not path.exists():
            continue
        for file in sorted(path.rglob("*")):
            if file.is_symlink():
                raise CatalogError(f"symlink in catalog: {file}")
            if file.is_file() and file.suffix == ".json":
                files.append((directory, file))
            elif file.is_file() and file.name != ".gitkeep":
                raise CatalogError(f"unexpected file in catalog: {file}")
    return files


# --------------------------------------------------------------------------- #
# Semantic validation context.
# --------------------------------------------------------------------------- #

class Context:
    def __init__(self):
        self.tables = {}
        for name in ENUM_TABLES:
            path = ROOT / "ruleset" / f"{name}.json"
            data = read_json(path)
            ids = [row["id"] for row in data["entries"]]
            if len(ids) != len(set(ids)):
                raise CatalogError(f"ruleset/{name}.json: duplicate entry id")
            self.tables[name] = set(ids)
        self.records = {}   # id -> (file, value)
        self.reference_edges = []      # (source_file, target_id, expected_kinds, owner_edge)

    def table(self, name):
        return self.tables[name]

    def ref(self, file, target, expected=None, owner=False):
        if not isinstance(target, str) or "." not in target:
            raise CatalogError(f"{file}: malformed reference {target!r}")
        if isinstance(expected, str):
            expected = (expected,)
        self.reference_edges.append((str(file), target, expected, owner))

    def refs(self, file, targets, expected=None, owner=False):
        for target in targets or []:
            self.ref(file, target, expected, owner)

    def member(self, file, value, allowed, label):
        if value not in allowed:
            raise CatalogError(f"{file}: unknown {label} {value!r}")

    def damage(self, file, groups):
        for group in groups or []:
            self.member(file, group["damage_type"], self.tables["damage_types"], "damage type")
            if "critical_behavior" in group:
                self.member(file, group["critical_behavior"],
                            self.tables["critical_behaviors"], "critical behavior")

    def ability(self, file, value, label="ability"):
        self.member(file, value, self.tables["attributes"], label)

    def requirement(self, file, node):
        if not node:
            return
        self.member(file, node["requirement_type"], self.tables["requirement_types"],
                    "requirement type")
        if "reference_id" in node:
            self.ref(file, node["reference_id"])
        for effect in node.get("failure_effects", []):
            self.effect(file, effect)

    def requirements(self, file, nodes):
        for node in nodes or []:
            self.requirement(file, node)

    def effect(self, file, node):
        if not node:
            return
        self.member(file, node["effect_type"], self.tables["effect_types"], "effect type")
        if "trigger" in node and node["trigger"]:
            self.member(file, node["trigger"], self.tables["trigger_events"], "trigger")
        if "operation" in node:
            self.member(file, node["operation"], {"add", "multiply", "replace"}, "operation")
        if "stacking_rule" in node:
            self.member(file, node["stacking_rule"], self.tables["stacking_rules"],
                        "stacking rule")
        if node.get("saving_throw"):
            self.saving_throw(file, node["saving_throw"])
        self.requirements(file, node.get("conditions"))
        self.requirements(file, node.get("termination_conditions"))
        self.scaling(file, node.get("scaling"))
        if "source_id" in node:
            self.ref(file, node["source_id"])

    def effects(self, file, nodes):
        for node in nodes or []:
            self.effect(file, node)

    def scaling(self, file, nodes):
        levels = [item.get("level") for item in nodes or [] if "level" in item]
        if len(levels) != len(set(levels)):
            raise CatalogError(f"{file}: duplicate scaling level")

    def saving_throw(self, file, node):
        if not node:
            return
        if "save_ability" in node:
            self.ability(file, node["save_ability"], "save ability")
        for key in ("on_save_success", "on_save_failure"):
            outcome = node.get(key)
            if outcome:
                self.effects(file, outcome.get("effects"))
                for condition in outcome.get("conditions", []):
                    self.member(file, condition, self.tables["conditions"], "condition")

    def targeting(self, file, node):
        if not node:
            return
        if "target_type" in node:
            self.member(file, node["target_type"], self.tables["target_types"],
                        "target type")
        self.requirements(file, node.get("target_requirements"))

    def area(self, file, node):
        if node:
            self.member(file, node["shape"], self.tables["area_shapes"], "area shape")

    def duration(self, file, node):
        if node:
            self.member(file, node["unit"], self.tables["duration_units"], "duration unit")

    def resource_cost(self, file, node):
        self.ref(file, node["resource_id"], "resource")

    def spell_grant(self, file, node):
        self.ref(file, node["spell_id"], "spell")
        if "resource_id" in node:
            self.ref(file, node["resource_id"], "resource")
        if "source_id" in node:
            self.ref(file, node["source_id"])
        if "level_basis" in node:
            self.member(file, node["level_basis"], self.tables["level_basis"], "level basis")
        if "recovery" in node:
            self.member(file, node["recovery"], self.tables["recovery_triggers"],
                        "recovery trigger")

    def spell_grants(self, file, nodes):
        for node in nodes or []:
            self.spell_grant(file, node)

    def proficiency(self, file, node):
        self.member(file, node["type"], self.tables["proficiency_types"],
                    "proficiency type")
        if node.get("type") == "saving_throw" and node.get("id"):
            self.ability(file, node["id"], "saving throw ability")
        if node.get("degree"):
            self.member(file, node["degree"], {"proficient", "expertise"}, "degree")

    def proficiencies(self, file, nodes):
        for node in nodes or []:
            self.proficiency(file, node)

    def choice(self, file, node):
        if node and "options" not in node:
            raise CatalogError(f"{file}: choice group needs options")

    def choices(self, file, nodes):
        for node in nodes or []:
            self.choice(file, node)

    def price(self, file, node):
        if node:
            self.member(file, node["currency"], self.tables["currencies"], "currency")

    def rarity(self, file, value):
        if value is not None:
            self.member(file, value, self.tables["rarities"], "rarity")

    def resources(self, file, nodes):
        for node in nodes or []:
            self.resource_cost(file, node)

    def item_ref(self, file, target):
        self.ref(file, target, ITEM_KINDS)

    def progression_levels(self, file, entries, label, minimum=1, maximum=CLASS_MAX_LEVEL,
                           key="level", exact=False):
        levels = [entry[key] for entry in entries]
        if len(levels) != len(set(levels)):
            raise CatalogError(f"{file}: duplicate level in {label}")
        if levels != sorted(levels):
            raise CatalogError(f"{file}: {label} levels must be ascending")
        if exact:
            if levels != list(range(minimum, maximum + 1)):
                raise CatalogError(f"{file}: {label} must cover levels {minimum}..{maximum}")
        for level in levels:
            if level < minimum or level > maximum:
                raise CatalogError(f"{file}: {label} level {level} outside {minimum}..{maximum}")

    def owner(self, file, owner_id, expected, label):
        record = self.records.get(owner_id)
        if record is None:
            raise CatalogError(f"{file}: missing dependency {owner_id!r}")
        if record[2] not in expected:
            raise CatalogError(f"{file}: {label} owner must be {' or '.join(expected)}")


# --------------------------------------------------------------------------- #
# Validation.
# --------------------------------------------------------------------------- #

def validate_manifest(ctx: Context):
    manifest = read_json(ROOT / "manifest.json")
    schema_path = ROOT / "schemas/common/manifest.schema.json"
    matches(manifest, read_json(schema_path), schema_path, "manifest.json")
    if manifest["languages"] != ["ru", "en"]:
        raise CatalogError("manifest.json: languages must be exactly [ru, en]")
    return manifest


def validate_ruleset(ctx: Context):
    seen = set()
    for file in sorted((ROOT / "ruleset").glob("*.json")):
        name = file.stem
        seen.add(name)
        data = read_json(file)
        if name in ENUM_TABLES:
            matches(data, read_json(ROOT / "schemas/common/ruleset.schema.json"),
                    ROOT / "schemas/common/ruleset.schema.json", str(file.relative_to(ROOT)))
        elif name == "experience_table":
            levels = data["levels"]
            if [row["level"] for row in levels] != list(range(1, GLOBAL_MAX_LEVEL + 1)):
                raise CatalogError(f"{file}: experience table must cover levels 1..{GLOBAL_MAX_LEVEL}")
            if levels[0]["xp"] != 0:
                raise CatalogError(f"{file}: level 1 xp must be 0")
            for previous, current in zip(levels, levels[1:]):
                if current["xp"] <= previous["xp"]:
                    raise CatalogError(f"{file}: xp must strictly increase")
        elif name == "proficiency_bonus":
            expected = 1
            for row in data["character_ranges"]:
                if row["min_level"] != expected or row["max_level"] < expected:
                    raise CatalogError(f"{file}: proficiency ranges must be ordered and contiguous")
                expected = row["max_level"] + 1
            if expected != GLOBAL_MAX_LEVEL + 1:
                raise CatalogError(f"{file}: proficiency progression must end at level {GLOBAL_MAX_LEVEL}")
        elif name == "multiclass_spell_slots":
            levels = data["levels"]
            if [row["level"] for row in levels] != list(range(1, GLOBAL_MAX_LEVEL + 1)):
                raise CatalogError(f"{file}: multiclass table must cover levels 1..{GLOBAL_MAX_LEVEL}")
            for row in levels:
                if len(row["slots"]) > 9:
                    raise CatalogError(f"{file}: no more than nine spell levels")
        else:
            raise CatalogError(f"{file}: unexpected ruleset file")
    missing = (ENUM_TABLES | POLICY_TABLES) - seen
    if missing:
        raise CatalogError(f"ruleset: missing table(s) {sorted(missing)}")


def validate_catalog_structure(ctx: Context):
    for file in sorted((ROOT / "schemas").rglob("*.schema.json")):
        check_schema(read_json(file), file)


def validate_objects(ctx: Context, files):
    for directory, file in files:
        kind = KINDS[directory]
        value = read_json(file)
        schema_file = ROOT / "schemas" / directory / f"{kind}.schema.json"
        matches(value, read_json(schema_file), schema_file, str(file.relative_to(ROOT)))
        identifier = value["id"]
        if "." not in identifier or identifier.split(".", 1)[0] != kind:
            raise CatalogError(f"{file}: ID must start with {kind!r}")
        if identifier in ctx.records:
            raise CatalogError(f"duplicate catalog ID {identifier}")
        ctx.records[identifier] = (file, value, kind)


def validate_semantics(ctx: Context):
    for identifier, (file, value, kind) in ctx.records.items():
        data = value
        where = str(file.relative_to(ROOT))
        if kind == "weapon":
            ctx.member(file, data["category"], {"simple", "martial"}, "weapon category")
            ctx.member(file, data["weapon_type"], {"melee", "ranged"}, "weapon type")
            ctx.member(file, data["weapon_group"], ctx.tables["weapon_groups"],
                       "weapon group")
            for prop in data["properties"]:
                ctx.member(file, prop, ctx.tables["weapon_properties"], "weapon property")
            if "mastery" in data:
                ctx.member(file, data["mastery"], ctx.tables["weapon_masteries"],
                           "weapon mastery")
                if data["mastery"] in data["properties"]:
                    raise CatalogError(f"{where}: mastery must be separate from properties")
            if "two_handed" in data["properties"] and data["hands_required"] < 2:
                raise CatalogError(f"{where}: two-handed weapon needs hands_required >= 2")
            if "ammunition" in data["properties"] and not data.get("ammunition_types"):
                raise CatalogError(f"{where}: ammunition weapon needs ammunition_types")
            for group in data.get("ammunition_types", []):
                ctx.member(file, group, ctx.tables["ammunition_types"], "ammunition type")
            for ability in data.get("attack_abilities", []):
                ctx.ability(file, ability, "attack ability")
            ctx.damage(file, data["damage"])
            ctx.damage(file, [data["versatile_damage"]] if data.get("versatile_damage") else [])
            ctx.damage(file, data.get("additional_damage"))
            if data.get("rarity") is not None:
                ctx.rarity(file, data["rarity"])
            ctx.requirements(file, data.get("requirements"))
            ctx.refs(file, data.get("feature_ids"), "feature")
            ctx.refs(file, data.get("action_ids"), "action")
            ctx.refs(file, data.get("effect_ids"), "effect")
            ctx.refs(file, data.get("resource_ids"), "resource")
            if data.get("base_weapon_id"):
                ctx.ref(file, data["base_weapon_id"], "weapon")
            ctx.price(file, data.get("price"))
        elif kind == "armor":
            ctx.member(file, data["category"], {"unarmored", "light", "medium", "heavy", "shield"},
                       "armor category")
            ctx.member(file, data["armor_type"], {"armor", "shield"}, "armor type")
            if data["armor_type"] == "shield" and data["category"] != "shield":
                raise CatalogError(f"{where}: shield type needs shield category")
            if data["category"] == "shield" and data["armor_type"] != "shield":
                raise CatalogError(f"{where}: shield category needs shield type")
            if data["armor_type"] == "armor" and data.get("base_ac") is None:
                raise CatalogError(f"{where}: armor needs base_ac")
            if data.get("ability_modifier") is not None:
                ctx.ability(file, data["ability_modifier"], "ability modifier")
            for damage_type in data.get("resistances", []) + data.get("immunities", []):
                ctx.member(file, damage_type, ctx.tables["damage_types"], "damage type")
            if data.get("rarity") is not None:
                ctx.rarity(file, data["rarity"])
            ctx.requirements(file, data.get("requirements"))
            ctx.refs(file, data.get("feature_ids"), "feature")
            ctx.refs(file, data.get("action_ids"), "action")
            ctx.refs(file, data.get("effect_ids"), "effect")
            ctx.refs(file, data.get("resource_ids"), "resource")
            if data.get("base_armor_id"):
                ctx.ref(file, data["base_armor_id"], "armor")
            ctx.price(file, data.get("price"))
        elif kind == "class":
            ctx.member(file, data["hit_die"], {6, 8, 10, 12}, "hit die")
            for ability in data.get("primary_abilities", []):
                ctx.ability(file, ability, "primary ability")
            ctx.refs(file, data.get("subclass_ids"), "subclass")
            ctx.refs(file, data.get("feature_ids"), "feature")
            ctx.refs(file, data.get("action_ids"), "action")
            ctx.refs(file, data.get("resource_ids"), "resource")
            ctx.refs(file, data.get("spell_list_ids"), "spell_list")
            ctx.choices(file, data.get("choice_groups"))
            ctx.progression_levels(file, data["progression"], "class progression",
                                   maximum=data["max_level"], exact=True)
            for entry in data["progression"]:
                ctx.refs(file, entry.get("feature_grants"), "feature")
                ctx.refs(file, entry.get("action_grants"), "action")
                ctx.spell_grants(file, entry.get("spell_grants"))
                ctx.resources(file, entry.get("resource_updates"))
                ctx.choices(file, entry.get("choice_groups"))
                ctx.proficiencies(file, entry.get("proficiency_grants"))
            creation = data.get("creation") or {}
            ctx.proficiencies(file, creation.get("saving_throw_proficiencies"))
            ctx.proficiencies(file, creation.get("skill_proficiencies"))
            ctx.proficiencies(file, creation.get("weapon_proficiencies"))
            ctx.proficiencies(file, creation.get("armor_training"))
            ctx.proficiencies(file, creation.get("tool_proficiencies"))
            ctx.refs(file, creation.get("starting_feature_ids"), "feature")
            ctx.refs(file, creation.get("starting_action_ids"), "action")
            ctx.spell_grants(file, creation.get("starting_spell_grants"))
            ctx.refs(file, creation.get("equipment_options"), ITEM_KINDS)
            spellcasting = data.get("spellcasting")
            if spellcasting:
                if spellcasting.get("ability"):
                    ctx.ability(file, spellcasting["ability"], "spellcasting ability")
                if spellcasting.get("casting_system"):
                    ctx.member(file, spellcasting["casting_system"],
                               ctx.tables["spellcasting_systems"], "casting system")
                if spellcasting.get("caster_progression"):
                    ctx.member(file, spellcasting["caster_progression"],
                               ctx.tables["caster_progressions"], "caster progression")
                if spellcasting.get("preparation_mode"):
                    ctx.member(file, spellcasting["preparation_mode"],
                               ctx.tables["preparation_modes"], "preparation mode")
                ctx.refs(file, spellcasting.get("spell_list_ids"), "spell_list")
                ctx.spell_grants(file, spellcasting.get("additional_spell_grants"))
            multiclassing = data.get("multiclassing") or {}
            ctx.requirements(file, multiclassing.get("requirements"))
            ctx.proficiencies(file, multiclassing.get("granted_proficiencies"))
            ctx.proficiencies(file, multiclassing.get("granted_armor_training"))
        elif kind == "subclass":
            ctx.ref(file, data["class_id"], "class", owner=True)
            ctx.requirements(file, data.get("requirements"))
            ctx.refs(file, data.get("feature_ids"), "feature")
            ctx.refs(file, data.get("action_ids"), "action")
            ctx.refs(file, data.get("resource_ids"), "resource")
            ctx.spell_grants(file, data.get("spell_grants"))
            ctx.refs(file, data.get("additional_spell_lists"), "spell_list")
            ctx.choices(file, data.get("choice_groups"))
            ctx.progression_levels(file, data["progression"], "subclass progression",
                                   minimum=data["unlock_level"], key="class_level")
            creation = data.get("creation") or {}
            ctx.refs(file, creation.get("feature_grants"), "feature")
            ctx.refs(file, creation.get("action_grants"), "action")
            ctx.spell_grants(file, creation.get("spell_grants"))
            ctx.proficiencies(file, creation.get("proficiency_grants"))
            ctx.refs(file, creation.get("resource_grants"), "resource")
            for entry in data["progression"]:
                ctx.refs(file, entry.get("feature_grants"), "feature")
                ctx.refs(file, entry.get("action_grants"), "action")
                ctx.spell_grants(file, entry.get("spell_grants"))
                ctx.resources(file, entry.get("resource_updates"))
        elif kind == "species":
            if data.get("edition"):
                ctx.member(file, data["edition"], {"2014", "2024"}, "edition")
            for increase in data.get("ability_score_increases", []):
                if increase.get("ability"):
                    ctx.ability(file, increase["ability"], "ability score increase")
                for ability in increase.get("options", []):
                    ctx.ability(file, ability, "ability score increase option")
                if increase.get("choose", 1) > len(increase.get("options", [increase.get("ability")])):
                    raise CatalogError(f"{where}: ability score choice exceeds options")
            for size in data["size_options"]:
                ctx.member(file, size, ctx.tables["creature_sizes"], "size")
            if data.get("default_size") is not None:
                ctx.member(file, data["default_size"], ctx.tables["creature_sizes"],
                           "default size")
            for sense in data.get("senses", []):
                ctx.member(file, sense["id"], ctx.tables["senses"], "sense")
            for damage_type in data.get("resistances", []) + data.get("immunities", []) + \
                    data.get("vulnerabilities", []):
                ctx.member(file, damage_type, ctx.tables["damage_types"], "damage type")
            ctx.refs(file, data.get("lineage_ids"), "lineage")
            ctx.refs(file, data.get("feature_ids"), "feature")
            ctx.refs(file, data.get("action_ids"), ("action", "species_action"))
            ctx.refs(file, data.get("resource_ids"), "resource")
            ctx.spell_grants(file, data.get("spell_grants"))
            ctx.choices(file, data.get("choice_groups"))
            creation = data.get("creation") or {}
            ctx.refs(file, creation.get("feature_grants"), "feature")
            ctx.refs(file, creation.get("action_grants"), ("action", "species_action"))
            ctx.spell_grants(file, creation.get("spell_grants"))
            ctx.refs(file, creation.get("resource_grants"), "resource")
            ctx.refs(file, creation.get("feat_grants"), "feat")
            ctx.progression_levels(file, data.get("progression", []), "species progression",
                                   maximum=GLOBAL_MAX_LEVEL, key="character_level")
            for entry in data.get("progression", []):
                ctx.refs(file, entry.get("feature_grants"), "feature")
                ctx.refs(file, entry.get("action_grants"), ("action", "species_action"))
                ctx.spell_grants(file, entry.get("spell_grants"))
                for sense in entry.get("sense_updates", []):
                    ctx.member(file, sense["id"], ctx.tables["senses"], "sense")
        elif kind == "lineage":
            if data.get("edition"):
                ctx.member(file, data["edition"], {"2014", "2024"}, "edition")
            for increase in data.get("ability_score_increases", []):
                if increase.get("ability"):
                    ctx.ability(file, increase["ability"], "ability score increase")
                for ability in increase.get("options", []):
                    ctx.ability(file, ability, "ability score increase option")
                if increase.get("choose", 1) > len(increase.get("options", [increase.get("ability")])):
                    raise CatalogError(f"{where}: ability score choice exceeds options")
            ctx.ref(file, data["species_id"], "species")
            ctx.member(file, data["lineage_type"], ctx.tables["lineage_types"],
                       "lineage type")
            ctx.requirements(file, data.get("requirements"))
            ctx.refs(file, data.get("feature_ids"), "feature")
            ctx.refs(file, data.get("action_ids"), ("action", "species_action"))
            ctx.refs(file, data.get("resource_ids"), "resource")
            ctx.spell_grants(file, data.get("spell_grants"))
            for ability in data.get("spellcasting_ability_options", []):
                ctx.ability(file, ability, "spellcasting ability")
            for damage_type in data.get("resistances", []) + data.get("immunities", []):
                ctx.member(file, damage_type, ctx.tables["damage_types"], "damage type")
            if data.get("damage_type") is not None:
                ctx.member(file, data["damage_type"], ctx.tables["damage_types"],
                           "damage type")
            ctx.progression_levels(file, data.get("progression", []), "lineage progression",
                                   maximum=GLOBAL_MAX_LEVEL, key="character_level")
            for entry in data.get("progression", []):
                ctx.refs(file, entry.get("feature_grants"), "feature")
                ctx.refs(file, entry.get("action_grants"), ("action", "species_action"))
                ctx.spell_grants(file, entry.get("spell_grants"))
        elif kind == "spell":
            ctx.member(file, data["school"], ctx.tables["spell_schools"], "spell school")
            for spell_type in data["spell_types"]:
                ctx.member(file, spell_type, ctx.tables["spell_types"], "spell type")
            ctx.member(file, data["activation_type"], ctx.tables["activation_types"],
                       "activation type")
            ctx.duration(file, data["casting_time"])
            ctx.duration(file, data["duration"])
            ctx.damage(file, data.get("damage"))
            ctx.effects(file, data.get("effects"))
            ctx.refs(file, data.get("class_ids"), "class")
            ctx.refs(file, data.get("spell_list_ids"), "spell_list")
            ctx.refs(file, data.get("granted_actions"), "action")
            ctx.requirements(file, data.get("requirements"))
            ctx.requirements(file, data.get("termination_conditions"))
            ctx.saving_throw(file, data.get("saving_throw"))
            if data.get("attack") and data["attack"].get("ability"):
                ctx.ability(file, data["attack"]["ability"], "attack ability")
            ctx.targeting(file, data.get("targeting"))
            ctx.area(file, data.get("area"))
            for material in (data.get("components") or {}).get("materials", []):
                if material.get("item_id"):
                    ctx.item_ref(file, material["item_id"])
            for row in (data.get("upcasting") or {}).get("level_thresholds", []):
                if "level" in row:
                    pass
        elif kind == "ammunition":
            ctx.member(file, data["ammunition_type"], ctx.tables["ammunition_types"],
                       "ammunition type")
            ctx.refs(file, data.get("compatible_weapon_ids"), "weapon")
            for group in data.get("compatible_weapon_groups", []):
                ctx.member(file, group, ctx.tables["weapon_groups"], "weapon group")
            ctx.damage(file, data.get("additional_damage"))
            if data.get("damage_type_override") is not None:
                ctx.member(file, data["damage_type_override"], ctx.tables["damage_types"],
                           "damage type")
            if data.get("rarity") is not None:
                ctx.rarity(file, data["rarity"])
            ctx.effects(file, data.get("effects_on_hit"))
            ctx.effects(file, data.get("effects_on_miss"))
            ctx.effects(file, data.get("effects_on_impact"))
            ctx.saving_throw(file, data.get("saving_throw"))
            ctx.area(file, data.get("area"))
            ctx.price(file, data.get("purchase_price"))
        elif kind == "consumable":
            ctx.member(file, data["consumable_type"], ctx.tables["consumable_types"],
                       "consumable type")
            ctx.member(file, data["activation_type"], ctx.tables["activation_types"],
                       "activation type")
            ctx.member(file, data["usage_method"], ctx.tables["usage_methods"],
                       "usage method")
            if data.get("rarity") is not None:
                ctx.rarity(file, data["rarity"])
            if data.get("consumption_trigger"):
                ctx.member(file, data["consumption_trigger"],
                           ctx.tables["consumption_triggers"], "consumption trigger")
            ctx.damage(file, data.get("damage"))
            ctx.effects(file, data.get("effects"))
            ctx.effects(file, data.get("side_effects"))
            ctx.saving_throw(file, data.get("saving_throw"))
            ctx.area(file, data.get("area"))
            ctx.targeting(file, data.get("targeting"))
            if data.get("spell_id"):
                ctx.ref(file, data["spell_id"], "spell")
            if data.get("remaining_item_id"):
                ctx.ref(file, data["remaining_item_id"], ITEM_KINDS)
            if data.get("scroll"):
                ctx.refs(file, data["scroll"].get("class_list_requirement"), "class")
            poison = data.get("poison") or {}
            if poison.get("delivery_type"):
                ctx.member(file, poison["delivery_type"], ctx.tables["delivery_types"],
                           "delivery type")
            ctx.requirements(file, data.get("requirements"))
            ctx.price(file, data.get("price"))
        elif kind == "feature":
            ctx.member(file, data["owner_type"], ctx.tables["owner_types"], "owner type")
            expected = {"class": "class", "subclass": "subclass", "species": "species",
                        "lineage": "lineage", "feat": "feat", "background": "background",
                        "item": ITEM_KINDS}.get(data["owner_type"], "class")
            ctx.owner(file, data["owner_id"], expected, "feature")
            ctx.member(file, data["feature_type"], ctx.tables["feature_types"],
                       "feature type")
            ctx.requirements(file, data.get("unlock_requirements"))
            ctx.requirements(file, data.get("activation_conditions"))
            ctx.refs(file, data.get("action_ids"), "action")
            ctx.refs(file, data.get("effect_ids"), "effect")
            ctx.refs(file, data.get("resource_ids"), "resource")
            ctx.spell_grants(file, data.get("spell_grants"))
            ctx.refs(file, data.get("replaces"), "feature")
            ctx.refs(file, data.get("modifies"), "feature")
            if data.get("stacking_rule"):
                ctx.member(file, data["stacking_rule"], ctx.tables["stacking_rules"],
                           "stacking rule")
        elif kind in {"action", "species_action"}:
            ctx.member(file, data["activation_type"], ctx.tables["activation_types"],
                       "activation type")
            if data.get("action_category"):
                ctx.member(file, data["action_category"], ctx.tables["action_categories"],
                           "action category")
            if data.get("feature_id"):
                ctx.ref(file, data["feature_id"], "feature")
            if data.get("class_id"):
                ctx.ref(file, data["class_id"], "class")
            if data.get("subclass_id"):
                ctx.ref(file, data["subclass_id"], "subclass")
            if data.get("species_id"):
                ctx.ref(file, data["species_id"], "species")
            if data.get("lineage_id"):
                ctx.ref(file, data["lineage_id"], "lineage")
            ctx.requirements(file, data.get("requirements"))
            ctx.targeting(file, data.get("targeting"))
            ctx.area(file, data.get("area"))
            ctx.duration(file, data.get("duration"))
            ctx.resources(file, data.get("resource_costs"))
            ctx.effects(file, data.get("effects"))
            ctx.area(file, data.get("area"))
        elif kind == "effect":
            ctx.effect(file, data)
            ctx.requirements(file, data.get("conditions"))
        elif kind == "resource":
            ctx.owner(file, data["owner_id"], tuple(KINDS.values()), "resource")
            if "max_value" not in data and "max_value_formula" not in data:
                raise CatalogError(f"{where}: resource needs max_value or max_value_formula")
            for recovery in data.get("recovery_rules", []):
                ctx.member(file, recovery["trigger"], ctx.tables["recovery_triggers"],
                           "recovery trigger")
            for trigger in data.get("reset_triggers", []):
                ctx.member(file, trigger, ctx.tables["recovery_triggers"], "reset trigger")
            if data.get("shared_resource_id"):
                ctx.ref(file, data["shared_resource_id"], "resource")
        elif kind == "feat":
            ctx.requirements(file, data.get("requirements"))
            for increase in data.get("attribute_increases", []):
                ctx.ability(file, increase["ability"], "ability")
            ctx.refs(file, data.get("feature_ids"), "feature")
            ctx.refs(file, data.get("action_ids"), "action")
            ctx.refs(file, data.get("effect_ids"), "effect")
            ctx.refs(file, data.get("resource_ids"), "resource")
            ctx.spell_grants(file, data.get("spell_grants"))
        elif kind == "background":
            for increase in data.get("ability_score_increases", []):
                ctx.ability(file, increase["ability"], "ability")
            for ability in data.get("ability_score_options", []):
                ctx.ability(file, ability, "ability score option")
            ctx.proficiencies(file, data.get("skill_proficiencies"))
            ctx.proficiencies(file, data.get("tool_proficiencies"))
            if data.get("feat_id"):
                ctx.ref(file, data["feat_id"], "feat")
            ctx.refs(file, data.get("feat_options"), "feat")
            ctx.refs(file, data.get("equipment_ids"), ITEM_KINDS)
            ctx.refs(file, data.get("feature_ids"), "feature")
            ctx.refs(file, data.get("action_ids"), "action")
            ctx.spell_grants(file, data.get("spell_grants"))
            ctx.price(file, data.get("starting_money"))
        elif kind == "spell_list":
            ctx.refs(file, data.get("class_ids"), "class")
            ctx.refs(file, data.get("spell_ids"), "spell")
        elif kind == "spellcasting_table":
            if data.get("class_id"):
                ctx.ref(file, data["class_id"], "class")
            levels = [row["level"] for row in data["rows"]]
            if levels != sorted(levels) or len(levels) != len(set(levels)):
                raise CatalogError(f"{where}: spellcasting rows must be ascending and unique")
            if levels and (levels[0] < 1 or levels[-1] > GLOBAL_MAX_LEVEL):
                raise CatalogError(f"{where}: spellcasting level outside 1..{GLOBAL_MAX_LEVEL}")
            for row in data["rows"]:
                if len(row.get("spell_slots", [])) > 9:
                    raise CatalogError(f"{where}: no more than nine spell levels")

    # Resolve references against the full index.
    for source_file, target, expected, _owner in ctx.reference_edges:
        if target not in ctx.records:
            raise CatalogError(f"{source_file}: missing dependency {target!r}")
        if expected is not None and ctx.records[target][2] not in expected:
            raise CatalogError(
                f"{source_file}: {target} must reference kind {' or '.join(expected)}")

    # Detect cycles in the object reference graph (ownership edges excluded).
    adjacency = {identifier: [] for identifier in ctx.records}
    by_file = {str(file.relative_to(ROOT)): identifier
               for identifier, (file, _value, _kind) in ctx.records.items()}
    for source_file, target, _expected, owner in ctx.reference_edges:
        if owner:
            continue
        source_id = by_file.get(source_file)
        if source_id is not None and target != source_id:
            adjacency[source_id].append(target)

    visiting, visited = set(), set()

    def visit(node):
        if node in visiting:
            raise CatalogError(f"cyclic dependency at {node}")
        if node in visited:
            return
        visiting.add(node)
        for target in adjacency[node]:
            visit(target)
        visiting.remove(node)
        visited.add(node)

    for node in adjacency:
        visit(node)


def validate():
    ctx = Context()
    manifest = validate_manifest(ctx)
    validate_ruleset(ctx)
    validate_catalog_structure(ctx)
    files = catalog_files()
    validate_objects(ctx, files)
    validate_semantics(ctx)
    return manifest, files


# --------------------------------------------------------------------------- #
# Build and release verification.
# --------------------------------------------------------------------------- #

def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def package_file(path: Path, files):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for source in sorted(files):
            info = zipfile.ZipInfo(source.relative_to(ROOT).as_posix(), ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "size_bytes": path.stat().st_size}


def shards(files):
    current, total = [], 0
    for file in files:
        size = file.stat().st_size
        if size > MAX_PACKAGE_SOURCE_BYTES:
            raise CatalogError(f"{file}: single object exceeds package source limit")
        if current and total + size > MAX_PACKAGE_SOURCE_BYTES:
            yield current
            current, total = [], 0
        current.append(file)
        total += size
    if current:
        yield current


def verify_release(path: Path):
    global ROOT
    release = read_json(path)
    schema_path = ROOT / "schemas/common/release.schema.json"
    matches(release, read_json(schema_path), schema_path, str(path))
    if release.get("format_version") != 6 or release.get("ruleset") != "bofa":
        raise CatalogError(f"{path}: incompatible release")
    packages = release.get("packages")
    if not isinstance(packages, dict) or "foundation" not in packages:
        raise CatalogError(f"{path}: foundation package missing")
    entries = {}
    total_expanded = 0
    for group, info in packages.items():
        category = group.rsplit("-", 1)[0] if group != "foundation" else "foundation"
        if (category not in ("foundation", *KINDS) or
                (category != "foundation" and not re.fullmatch(r"[0-9]{3}", group.rsplit("-", 1)[-1])) or
                not isinstance(info, dict)):
            raise CatalogError(f"{path}: invalid package group {group}")
        if set(info) != {"file", "sha256", "size_bytes"}:
            raise CatalogError(f"{path}: invalid package metadata {group}")
        name = info["file"]
        if not isinstance(name, str) or not re.fullmatch(rf"bofa-{re.escape(group)}-[a-zA-Z0-9.-]+\.zip", name):
            raise CatalogError(f"{path}: unsafe package filename")
        package_path = path.parent / name
        if package_path.is_symlink() or not package_path.is_file():
            raise CatalogError(f"{path}: missing or unsafe package {name}")
        data = package_path.read_bytes()
        if len(data) != info["size_bytes"] or hashlib.sha256(data).hexdigest() != info["sha256"]:
            raise CatalogError(f"{path}: corrupt package {name}")
        with zipfile.ZipFile(package_path) as archive:
            listed = archive.infolist()
            if (len(listed) + len(entries) > 100_000 or
                    sum(item.file_size for item in listed) + total_expanded > MAX_TOTAL_RELEASE_BYTES):
                raise CatalogError(f"{path}: release expansion limit exceeded")
            if archive.testzip() is not None:
                raise CatalogError(f"{path}: corrupt ZIP entry in {name}")
            for item in listed:
                total_expanded += item.file_size
                parts = Path(item.filename).parts
                if (not parts or ".." in parts or item.filename.startswith("/")
                        or "\\" in item.filename or item.is_dir()):
                    raise CatalogError(f"{path}: unsafe ZIP entry in {name}")
                expected_root = ("ruleset", "schemas") if category == "foundation" else ("catalog",)
                if parts[0] not in expected_root or item.filename in entries:
                    raise CatalogError(f"{path}: unexpected or duplicated ZIP entry {item.filename}")
                if category != "foundation" and (len(parts) < 3 or parts[1] != category):
                    raise CatalogError(f"{path}: catalog entry in wrong package {item.filename}")
                entries[item.filename] = archive.read(item)
    actual_ids = []
    for name, data in entries.items():
        if name.startswith("catalog/"):
            try:
                obj = json.loads(data)
                actual_ids.append(obj["id"])
            except (ValueError, KeyError, TypeError) as exc:
                raise CatalogError(f"{path}: invalid catalog entry {name}") from exc
    if (len(actual_ids) != release.get("object_count") or
            sorted(actual_ids) != release.get("catalog_ids") or len(set(actual_ids)) != len(actual_ids)):
        raise CatalogError(f"{path}: object index does not match packages")
    with tempfile.TemporaryDirectory(prefix="bofa-verify-") as directory:
        bundle_root = Path(directory)
        source_manifest_keys = ("format_version", "ruleset", "version", "languages", "status", "description")
        (bundle_root / "manifest.json").write_bytes(canonical({key: release[key] for key in source_manifest_keys}))
        for name, data in entries.items():
            destination = bundle_root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        original_root = ROOT
        try:
            ROOT = bundle_root
            _, catalog = validate()
        finally:
            ROOT = original_root
        if len(catalog) != len(actual_ids):
            raise CatalogError(f"{path}: catalog index does not match validated bundle")
    return release


def backup_release(target: Path):
    current = target / "manifest.json"
    if not current.exists():
        return
    release = verify_release(current)
    digest = hashlib.sha256(current.read_bytes()).hexdigest()[:16]
    name = f"{release['version']}-{digest}"
    backups = target / "backups"
    backups.mkdir(exist_ok=True)
    destination = backups / name
    if destination.exists():
        verify_release(destination / "manifest.json")
        return
    temporary = Path(tempfile.mkdtemp(prefix=".backup-", dir=backups))
    try:
        shutil.copy2(current, temporary / "manifest.json")
        for info in release["packages"].values():
            shutil.copy2(target / info["file"], temporary / info["file"])
        verify_release(temporary / "manifest.json")
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def prune_backups(target: Path):
    backups = target / "backups"
    if not backups.exists():
        return
    versions = sorted((item for item in backups.iterdir() if item.is_dir() and
                       not item.is_symlink() and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+-[0-9a-f]{16}", item.name)),
                      key=lambda item: item.stat().st_mtime, reverse=True)
    for stale in versions[5:]:
        if not stale.resolve().is_relative_to(backups.resolve()):
            raise CatalogError(f"unsafe backup path: {stale}")
        shutil.rmtree(stale)


def restore(version: str):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise CatalogError("restore version must be MAJOR.MINOR.PATCH")
    target = ROOT / "dist"
    backups = target / "backups"
    candidates = sorted(backups.glob(f"{version}-*"), key=lambda item: item.stat().st_mtime, reverse=True)
    if not candidates:
        raise CatalogError(f"no backup for {version}")
    source = candidates[0] / "manifest.json"
    release = verify_release(source)
    backup_release(target)
    for info in release["packages"].values():
        original = candidates[0] / info["file"]
        destination = target / info["file"]
        if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest() == info["sha256"]:
            continue
        shutil.copy2(original, destination)
    fd, temp_name = tempfile.mkstemp(prefix="bofa-restore-", suffix=".json", dir=target)
    os.close(fd)
    temporary = Path(temp_name)
    try:
        temporary.write_bytes(source.read_bytes())
        verify_release(temporary)
        os.replace(temporary, target / "manifest.json")
    finally:
        temporary.unlink(missing_ok=True)
    prune_backups(target)
    return target / "manifest.json"


def build():
    manifest, catalog = validate()
    target = ROOT / "dist"
    target.mkdir(exist_ok=True)
    version = manifest["version"]
    groups = {"foundation": sorted((ROOT / "ruleset").glob("*.json")) +
              sorted((ROOT / "schemas").rglob("*.schema.json"))}
    for directory, kind in KINDS.items():
        selected = [file for category, file in catalog if category == directory]
        for number, chunk in enumerate(shards(selected), start=1):
            groups[f"{directory}-{number:03d}"] = chunk
    packages = {}
    for name, files in groups.items():
        fd, temp_name = tempfile.mkstemp(prefix="bofa-build-", suffix=".zip", dir=target)
        os.close(fd)
        temp_path = Path(temp_name)
        try:
            info = package_file(temp_path, files)
            destination = target / f"bofa-{name}-{version}-{info['sha256'][:16]}.zip"
            os.replace(temp_path, destination)
            packages[name] = dict(info, file=destination.name)
        finally:
            temp_path.unlink(missing_ok=True)
    published = dict(manifest, packages=packages,
                     object_count=len(catalog),
                     catalog_ids=sorted(read_json(file)["id"] for _, file in catalog))
    fd, temp_name = tempfile.mkstemp(prefix="bofa-manifest-", suffix=".json", dir=target)
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        temp_path.write_bytes(canonical(published))
        verify_release(temp_path)
        previous = target / "manifest.json"
        if previous.exists() and read_json(previous)["version"] != published["version"]:
            backup_release(target)
        os.replace(temp_path, target / "manifest.json")
        prune_backups(target)
    finally:
        temp_path.unlink(missing_ok=True)
    return target / "manifest.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate", "build", "verify-release", "restore"))
    parser.add_argument("--version", help="Version to restore from local verified backups")
    args = parser.parse_args()
    try:
        result = (validate() if args.command == "validate" else
                  build() if args.command == "build" else
                  verify_release(ROOT / "dist" / "manifest.json") if args.command == "verify-release" else
                  restore(args.version or ""))
    except (CatalogError, OSError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        print(f"D&D BofA catalog invalid: {exc}", file=sys.stderr)
        return 1
    print(f"validated {len(result[1])} catalog object(s)" if args.command == "validate"
          else f"built {result}" if args.command == "build"
          else f"verified {result['object_count']} catalog object(s)" if args.command == "verify-release"
          else f"restored {result}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
