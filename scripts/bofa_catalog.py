#!/usr/bin/env python3
"""Validate and build the data-only BofA catalog. No network or server required."""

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

# Catalog directory name -> singular object kind (and the ID segment ``bofa:<kind>:<slug>``).
KINDS = {
    "weapons": "weapon",
    "armor": "armor",
    "gear": "gear",
    "tools": "tool",
    "consumables": "consumable",
    "creatures": "creature",
    "spells": "spell",
    "actions": "action",
    "class_actions": "class_action",
    "species_actions": "species_action",
    "effects": "effect",
    "resources": "resource",
    "species": "species",
    "classes": "class",
    "backgrounds": "background",
    "feats": "feat",
    "recipes": "recipe",
    "enchantments": "enchantment",
}

# Object kinds that together make up the "equipment" umbrella (weapon/armor/gear/tool)
# plus consumables, which keep their own kind because of their distinct mechanics.
ITEM_KINDS = ("weapon", "armor", "gear", "tool")

# ruleset/*.json tables with an ``entries`` array of ``{id, name, ...}``.
ENUM_TABLES = {
    "attributes", "skills", "damage_types", "conditions", "action_types",
    "spell_schools", "spell_types", "currencies", "rarities", "weapon_categories",
    "weapon_families", "weapon_properties", "weapon_masteries", "armor_categories", "gear_categories",
    "creature_types", "creature_sizes", "jewelry_subcategories",
    "equipment_slots", "proficiency_types", "tool_categories", "senses", "area_shapes",
    "feat_categories", "background_groups", "class_categories", "alignments",
    "equipment_sections",
}
# ruleset/*.json tables with a dedicated, non-``entries`` shape.
POLICY_TABLES = {"xp_table", "proficiency_bonus", "campaign_settings"}

CLASS_MAX_LEVEL = 20
GLOBAL_MAX_LEVEL = 20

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
            elif schema.get("additionalProperties", True) is False:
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
    if root.exists():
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
    def __init__(self, allow_missing_tables=False):
        self.tables = {}
        for name in ENUM_TABLES:
            path = ROOT / "ruleset" / f"{name}.json"
            if allow_missing_tables and not path.exists():
                # Verifying an older release that predates a newer ruleset table.
                self.tables[name] = set()
                continue
            data = read_json(path)
            ids = [row["id"] for row in data["entries"]]
            if len(ids) != len(set(ids)):
                raise CatalogError(f"ruleset/{name}.json: duplicate entry id")
            self.tables[name] = set(ids)
        self.attributes = self.tables["attributes"]
        self.skills = self.tables["skills"]
        self.damage_types = self.tables["damage_types"]
        self.conditions = self.tables["conditions"]
        self.action_types = self.tables["action_types"]
        self.spell_schools = self.tables["spell_schools"]
        self.spell_types = self.tables["spell_types"]
        self.currencies = self.tables["currencies"]
        self.rarities = self.tables["rarities"]
        self.weapon_categories = self.tables["weapon_categories"]
        self.weapon_families = self.tables["weapon_families"]
        self.weapon_properties = self.tables["weapon_properties"]
        self.weapon_masteries = self.tables["weapon_masteries"]
        self.armor_categories = self.tables["armor_categories"]
        self.gear_categories = self.tables["gear_categories"]
        self.creature_types = self.tables["creature_types"]
        self.creature_sizes = self.tables["creature_sizes"]
        self.jewelry_subcategories = self.tables["jewelry_subcategories"]
        self.equipment_slots = self.tables["equipment_slots"]
        self.tool_categories = self.tables["tool_categories"]
        self.senses = self.tables["senses"]
        self.area_shapes = self.tables["area_shapes"]
        self.feat_categories = self.tables["feat_categories"]
        self.background_groups = self.tables["background_groups"]
        self.class_categories = self.tables["class_categories"]
        self.records = {}          # id -> (file, value)
        self.refs = []             # (source_file, target_id, expected_kind, executes)

    # -- reference helpers --------------------------------------------------- #

    def ref(self, file, target, expected_kind=None, executes=False):
        if not isinstance(target, str) or not target.startswith("bofa:"):
            raise CatalogError(f"{file}: malformed reference {target!r}")
        if isinstance(expected_kind, str):
            expected_kind = (expected_kind,)
        self.refs.append((str(file), target, expected_kind, executes))

    def refs_many(self, file, targets, expected_kind=None, executes=False):
        for target in targets or []:
            self.ref(file, target, expected_kind, executes)

    def member(self, file, value, allowed, label):
        if value not in allowed:
            raise CatalogError(f"{file}: unknown {label} {value!r}")

    def attr_map(self, file, mapping, label="attribute"):
        for key in (mapping or {}):
            self.member(file, key, self.attributes, label)

    # -- shared structure checks -------------------------------------------- #

    def price(self, file, node):
        if node is None:
            return
        for amounts in ([node["amounts"]] if "amounts" in node else []) + node.get("alternatives", []):
            for currency in amounts:
                self.member(file, currency, self.currencies, "currency")

    def damage_groups(self, file, groups):
        ids = [group["id"] for group in groups or []]
        if len(ids) != len(set(ids)):
            raise CatalogError(f"{file}: duplicate damage group id")
        for group in groups or []:
            self.member(file, group["damage_type"], self.damage_types, "damage type")
            if "scaling_attribute" in group:
                self.member(file, group["scaling_attribute"], self.attributes, "scaling attribute")
        return ids

    def healing(self, file, node):
        if node and "scaling_attribute" in node:
            self.member(file, node["scaling_attribute"], self.attributes, "scaling attribute")

    def proficiency(self, file, node):
        kind = node["type"]
        if kind == "skill":
            self.member(file, node.get("id", ""), self.skills, "skill")
        elif kind == "weapon":
            self.member(file, node.get("category", ""), self.weapon_categories, "weapon category")
        elif kind == "armor":
            self.member(file, node.get("category", ""), self.armor_categories - {"shield"}, "armor category")
        elif kind == "shield":
            pass
        elif kind == "tool":
            self.member(file, node.get("category", ""), self.tool_categories, "tool category")
        elif kind == "language":
            pass
        elif kind == "saving_throw":
            self.member(file, node.get("attribute", ""), self.attributes, "attribute")

    def requirements(self, file, node):
        if not node:
            return
        self.attr_map(file, node.get("attributes"))
        self.refs_many(file, node.get("class_ids"), "class")
        self.refs_many(file, node.get("species_ids"), "species")
        self.refs_many(file, node.get("feat_ids"), "feat")
        self.refs_many(file, node.get("action_ids"), "action")
        for item in node.get("proficiencies", []):
            self.proficiency(file, item)
        for cost in node.get("resource_minimums", []):
            self.ref(file, cost["resource_id"], "resource")
        for condition in node.get("required_condition_ids", []) + node.get("forbidden_condition_ids", []):
            self.member(file, condition, self.conditions, "condition")

    def attack(self, file, node):
        if node and "attribute" in node:
            self.member(file, node["attribute"], self.attributes, "attack attribute")

    def saving_throw(self, file, node):
        if not node:
            return
        self.member(file, node["attribute"], self.attributes, "saving throw attribute")
        for outcome in (node.get("on_success"), node.get("on_failure")):
            if not outcome:
                continue
            self.refs_many(file, outcome.get("effect_ids"), "effect", executes=True)
            for condition in outcome.get("condition_ids", []):
                self.member(file, condition, self.conditions, "condition")

    def target(self, file, node):
        if not node:
            return
        area = node.get("area")
        if area:
            self.member(file, area["shape"], self.area_shapes, "area shape")

    def duration(self, file, node):
        if not node:
            return
        if node.get("unit") == "condition":
            self.member(file, node.get("condition_id", ""), self.conditions, "condition")

    def trigger(self, file, node):
        if not node:
            return
        for condition in node.get("condition_ids", []):
            self.member(file, condition, self.conditions, "condition")

    def modifier(self, file, node):
        pass  # target names are open-ended; value/stating validated by schema.

    def operation(self, file, node):
        op_type = node["type"]
        self.target(file, node.get("target"))
        self.duration(file, node.get("duration"))
        if "damage" in node:
            self.damage_groups(file, node["damage"])
        if "healing" in node:
            self.healing(file, node["healing"])
        if "temporary_hp" in node:
            self.healing(file, node["temporary_hp"])
        if "attribute" in node:
            self.member(file, node["attribute"], self.attributes, "attribute")
        if "condition_id" in node:
            self.member(file, node["condition_id"], self.conditions, "condition")
        if "resource_id" in node:
            self.ref(file, node["resource_id"], "resource")
        if "creature_id" in node:
            self.ref(file, node["creature_id"], "creature", executes=(op_type == "summon_creature"))
        self.refs_many(file, node.get("effect_ids"), "effect", executes=True)
        self.refs_many(file, node.get("action_ids"), "action", executes=(op_type == "grant_action"))

    def effect(self, file, node):
        if not node:
            return
        self.trigger(file, node.get("trigger"))
        for condition in node.get("condition_ids", []):
            self.member(file, condition, self.conditions, "condition")
        self.target(file, node.get("target"))
        for operation in node.get("operations", []):
            self.operation(file, operation)
        self.duration(file, node.get("duration"))

    def action(self, file, node):
        if not node:
            return
        self.member(file, node["type"], self.action_types, "action type")
        self.target(file, node.get("target"))
        self.attack(file, node.get("attack"))
        self.saving_throw(file, node.get("saving_throw"))
        self.damage_groups(file, node.get("damage"))
        for group in node.get("healing", []):
            self.healing(file, group)
        for effect in node.get("effects", []):
            self.effect(file, effect)
        for condition in node.get("condition_ids", []):
            self.member(file, condition, self.conditions, "condition")
        self.requirements(file, node.get("requirements"))
        for trigger in node.get("triggers", []):
            self.trigger(file, trigger)
        for cost in node.get("resource_costs", []):
            self.ref(file, cost["resource_id"], "resource")
        for cost in node.get("consumable_costs", []):
            self.ref(file, cost["consumable_id"], "consumable")
        self.duration(file, node.get("duration"))

    def feature_payload(self, file, node):
        for item in node.get("modifiers", []):
            self.modifier(file, item)
        for item in node.get("proficiencies", []):
            self.proficiency(file, item)
        for item in node.get("actions", []):
            self.action(file, item)
        self.refs_many(file, node.get("action_ids"), "action")
        self.refs_many(file, node.get("spell_ids"), "spell")
        self.refs_many(file, node.get("resource_ids"), "resource")
        for effect in node.get("effects", []):
            self.effect(file, effect)

    def feature(self, file, node):
        if not node:
            return
        self.feature_payload(file, node)

    def progression(self, file, node, feature_kind=None):
        if not node:
            return
        if node.get("features") and node.get("feature_ids"):
            raise CatalogError(f"{file}: use either features or feature_ids, not both")
        for feature in node.get("features", []):
            self.feature(file, feature)
        self.refs_many(file, node.get("feature_ids"), feature_kind)
        self.attr_map(file, node.get("attribute_increase"))
        for gain in node.get("resource_gains", []):
            self.ref(file, gain["resource_id"], "resource")
        for innate in node.get("innate_spells", []):
            self.ref(file, innate["spell_id"], "spell")

    def progression_levels(self, file, entries, label, minimum=1, maximum=GLOBAL_MAX_LEVEL, exact=False):
        """Validate one independent progression: ordered, unique, inside its level range."""
        levels = [entry["level"] for entry in entries]
        if exact:
            expected = list(range(minimum, maximum + 1))
            if levels != expected:
                raise CatalogError(
                    f"{file}: {label} must cover levels {minimum}..{maximum}")
            return
        if len(levels) != len(set(levels)):
            raise CatalogError(f"{file}: duplicate level in {label}")
        if levels != sorted(levels):
            raise CatalogError(f"{file}: {label} levels must be ascending")
        for level in levels:
            if level < minimum or level > maximum:
                raise CatalogError(
                    f"{file}: {label} level {level} outside {minimum}..{maximum}")

    def item_amount(self, file, node, label="item"):
        self.ref(file, node["item_id"], None)
        if node.get("amount", 1) < 1:
            raise CatalogError(f"{file}: {label} amount must be positive")

    def defenses(self, file, node):
        if not node:
            return
        for damage_type in node.get("damage_types", []):
            self.member(file, damage_type, self.damage_types, "damage type")
        for condition in node.get("conditions", []):
            self.member(file, condition, self.conditions, "condition")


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
    for file in sorted((ROOT / "ruleset").glob("*.json")):
        name = file.stem
        data = read_json(file)
        if name in ENUM_TABLES:
            matches(data, read_json(ROOT / "schemas/common/ruleset.schema.json"),
                    ROOT / "schemas/common/ruleset.schema.json", str(file.relative_to(ROOT)))
            if name == "equipment_sections":
                listed = []
                for row in data["entries"]:
                    section_kinds = row.get("kinds")
                    if not section_kinds:
                        raise CatalogError(f"{file}: section {row['id']} needs kinds")
                    for kind in section_kinds:
                        if kind not in KINDS.values():
                            raise CatalogError(f"{file}: unknown kind {kind!r}")
                        listed.append(kind)
                expected = (*ITEM_KINDS, "consumable")
                if sorted(listed) != sorted(expected):
                    raise CatalogError(
                        f"{file}: sections must cover every item kind exactly once")
        elif name == "xp_table":
            levels = data["levels"]
            if len(levels) != GLOBAL_MAX_LEVEL:
                raise CatalogError(f"{file}: xp table must span levels 1..{GLOBAL_MAX_LEVEL}")
            for i, row in enumerate(levels, start=1):
                if row["level"] != i or row["xp"] < 0:
                    raise CatalogError(f"{file}: malformed xp table at level {i}")
                if i > 1 and row["xp"] <= levels[i - 2]["xp"]:
                    raise CatalogError(f"{file}: xp must strictly increase")
            if levels[0]["xp"] != 0:
                raise CatalogError(f"{file}: level 1 xp must be 0")
        elif name == "proficiency_bonus":
            expected = 1
            for row in data["character_ranges"]:
                if row["min_level"] != expected or row["max_level"] < expected:
                    raise CatalogError(f"{file}: proficiency ranges must be ordered and contiguous")
                expected = row["max_level"] + 1
            if expected != GLOBAL_MAX_LEVEL + 1:
                raise CatalogError(f"{file}: proficiency progression must end at level {GLOBAL_MAX_LEVEL}")
        elif name == "campaign_settings":
            ids = [row["id"] for row in data["settings"]]
            if len(ids) != len(set(ids)):
                raise CatalogError(f"{file}: duplicate campaign setting id")
            for row in data["settings"]:
                if row["type"] not in ("boolean", "choice"):
                    raise CatalogError(f"{file}: invalid setting type {row['type']!r}")
                if row["type"] == "choice" and (not row.get("options") or row["default"] not in row["options"]):
                    raise CatalogError(f"{file}: choice setting {row['id']} needs options containing its default")
        else:
            raise CatalogError(f"{file}: unexpected ruleset file")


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
        if value["kind"] != kind or not identifier.startswith(f"bofa:{kind}:"):
            raise CatalogError(f"{file}: ID/kind does not match directory")
        if identifier in ctx.records:
            raise CatalogError(f"duplicate catalog ID {identifier}")
        ctx.records[identifier] = (file, value)


def validate_semantics(ctx: Context):
    for identifier, (file, value) in ctx.records.items():
        kind = value["kind"]
        data = value["data"]
        where = str(file.relative_to(ROOT))
        # Top-level generic references resolve to any existing object.
        ctx.refs_many(file, value.get("references"))
        if kind == "weapon":
            ctx.member(file, data["category"], ctx.weapon_categories, "weapon category")
            ctx.member(file, data["family"], ctx.weapon_families, "weapon family")
            properties = data["properties"]
            for prop in properties:
                ctx.member(file, prop, ctx.weapon_properties, "weapon property")
            ctx.member(file, data["mastery"], ctx.weapon_masteries, "weapon mastery")
            weapon_range = data.get("range")
            if weapon_range and weapon_range["long"] < weapon_range["normal"]:
                raise CatalogError(f"{where}: weapon range.long must be >= range.normal")
            if "ammunition" in properties:
                if not weapon_range:
                    raise CatalogError(f"{where}: ammunition weapon requires range")
                if not data.get("ammunition_id"):
                    raise CatalogError(f"{where}: ammunition weapon requires ammunition_id")
            elif data.get("ammunition_id"):
                raise CatalogError(f"{where}: ammunition_id requires the ammunition property")
            if ("range" in properties or "thrown" in properties) and not weapon_range:
                raise CatalogError(f"{where}: ranged weapon requires a range object")
            if data.get("ammunition_id"):
                ctx.ref(file, data["ammunition_id"], "consumable")
            ctx.member(file, data["rarity"], ctx.rarities, "rarity")
            for slot in data.get("slots", []):
                ctx.member(file, slot, ctx.equipment_slots, "equipment slot")
            if not data.get("attacks"):
                raise CatalogError(f"{where}: weapon requires at least one attack")
            for attack in data["attacks"]:
                ctx.action(file, attack)
            ctx.attr_map(file, data.get("attribute_bonuses"))
            for item in data.get("modifiers", []):
                ctx.modifier(file, item)
            ctx.requirements(file, data.get("requirements"))
            for effect in data.get("effects", []):
                ctx.effect(file, effect)
            for effect in data.get("hidden_properties", []):
                ctx.effect(file, effect)
            ctx.price(file, data.get("price"))
        elif kind == "armor":
            ctx.member(file, data["category"], ctx.armor_categories, "armor category")
            ctx.member(file, data["rarity"], ctx.rarities, "rarity")
            for slot in data.get("slots", []):
                ctx.member(file, slot, ctx.equipment_slots, "equipment slot")
            if data["category"] == "shield":
                if "ac_bonus" not in data:
                    raise CatalogError(f"{where}: shield requires ac_bonus")
                if "ac" in data:
                    raise CatalogError(f"{where}: shield must not define base ac")
            else:
                if "ac" not in data:
                    raise CatalogError(f"{where}: armor requires ac")
                ctx.attr_map(file, data["ac"].get("scaling_attributes"))
            ctx.attr_map(file, data.get("attribute_bonuses"))
            for item in data.get("modifiers", []):
                ctx.modifier(file, item)
            ctx.requirements(file, data.get("requirements"))
            for effect in data.get("effects", []):
                ctx.effect(file, effect)
            for effect in data.get("hidden_properties", []):
                ctx.effect(file, effect)
            ctx.price(file, data.get("price"))
        elif kind == "gear":
            ctx.member(file, data["category"], ctx.gear_categories, "gear category")
            ctx.member(file, data["rarity"], ctx.rarities, "rarity")
            if data["category"] == "jewelry" and "subcategory" in data:
                ctx.member(file, data["subcategory"], ctx.jewelry_subcategories,
                           "jewelry subcategory")
            for slot in data.get("slots", []):
                ctx.member(file, slot, ctx.equipment_slots, "equipment slot")
            ctx.attr_map(file, data.get("attribute_bonuses"))
            for item in data.get("modifiers", []):
                ctx.modifier(file, item)
            ctx.requirements(file, data.get("requirements"))
            for effect in data.get("effects", []):
                ctx.effect(file, effect)
            for effect in data.get("hidden_properties", []):
                ctx.effect(file, effect)
            ctx.refs_many(file, data.get("compatible_consumable_ids"), "consumable")
            ctx.price(file, data.get("price"))
        elif kind == "tool":
            ctx.member(file, data["category"], ctx.tool_categories, "tool category")
            ctx.member(file, data["rarity"], ctx.rarities, "rarity")
            for slot in data.get("slots", []):
                ctx.member(file, slot, ctx.equipment_slots, "equipment slot")
            for item in data.get("modifiers", []):
                ctx.modifier(file, item)
            ctx.requirements(file, data.get("requirements"))
            for effect in data.get("effects", []):
                ctx.effect(file, effect)
            ctx.price(file, data.get("price"))
        elif kind == "consumable":
            ctx.member(file, data["rarity"], ctx.rarities, "rarity")
            ctx.price(file, data.get("price"))
            for target in data.get("compatible_ids", []):
                expected = "weapon" if data["group"] == "weapon" else (
                    "spell" if data["group"] == "magic" else None)
                ctx.ref(file, target, expected)
            for change in data.get("damage_changes", []):
                ctx.damage_groups(file, [change["group"]])
                if change["operation"] == "replace" and not change.get("replaces_group_id"):
                    raise CatalogError(f"{where}: replace damage change needs replaces_group_id")
                if change["operation"] == "replace" and not data.get("compatible_ids"):
                    raise CatalogError(f"{where}: damage change requires explicit compatible ids")
            ctx.healing(file, data.get("healing"))
            for item in data.get("modifiers", []):
                ctx.modifier(file, item)
            for condition in data.get("condition_ids", []):
                ctx.member(file, condition, ctx.conditions, "condition")
            for effect in data.get("effects", []):
                ctx.effect(file, effect)
            ctx.duration(file, data.get("duration"))
            ctx.target(file, data.get("target"))
            ctx.action(file, data.get("use"))
            ctx.requirements(file, data.get("requirements"))
        elif kind == "creature":
            ctx.member(file, data["type"], ctx.creature_types, "creature type")
            ctx.member(file, data["size"], ctx.creature_sizes, "creature size")
            if set(data["attributes"]) != ctx.attributes:
                raise CatalogError(f"{where}: creature must define exactly the six attributes")
            for item in data.get("skills", []) + data.get("saving_throws", []):
                ctx.proficiency(file, item)
            for action in data.get("actions", []):
                ctx.action(file, action)
            ctx.refs_many(file, data.get("action_ids"), "action")
            for effect in data.get("passive_effects", []):
                ctx.effect(file, effect)
            ctx.refs_many(file, data.get("spell_ids"), "spell")
            for cost in data.get("resources", []):
                ctx.ref(file, cost["resource_id"], "resource")
            for key in ("resistances", "vulnerabilities", "immunities"):
                ctx.defenses(file, data.get(key))
            for sense in data.get("senses", []):
                ctx.member(file, sense["id"], ctx.senses, "sense")
            ctx.refs_many(file, data.get("equipment_ids"), ITEM_KINDS)
            variants = [v["slug"] for v in data.get("variants", [])]
            if len(variants) != len(set(variants)):
                raise CatalogError(f"{where}: duplicate creature variant slug")
            for variant in data.get("variants", []):
                ctx.attr_map(file, variant.get("attributes"))
                for action in variant.get("actions", []):
                    ctx.action(file, action)
                ctx.refs_many(file, variant.get("action_ids"), "action")
                ctx.refs_many(file, variant.get("spell_ids"), "spell")
                for cost in variant.get("resources", []):
                    ctx.ref(file, cost["resource_id"], "resource")
                for key in ("resistances", "vulnerabilities", "immunities"):
                    ctx.defenses(file, variant.get(key))
            if data.get("phases") and not data.get("boss"):
                raise CatalogError(f"{where}: phases are only allowed for bosses")
            for phase in data.get("phases", []):
                for action in phase.get("actions", []):
                    ctx.action(file, action)
                ctx.refs_many(file, phase.get("action_ids"), "action")
                for cost in phase.get("resources", []):
                    ctx.ref(file, cost["resource_id"], "resource")
                for key in ("resistances", "immunities"):
                    ctx.defenses(file, phase.get(key))
        elif kind == "spell":
            ctx.member(file, data["school"], ctx.spell_schools, "spell school")
            ctx.member(file, data["type"], ctx.spell_types, "spell type")
            if not data.get("class_ids") and not data.get("species_ids"):
                raise CatalogError(
                    f"{where}: spell must list class_ids or species_ids")
            sd = data.get("short_description") or {}
            for lang in ("ru", "en"):
                if len(sd.get(lang, "")) > 200:
                    raise CatalogError(f"{where}: short_description.{lang} exceeds 200 chars")
            ctx.refs_many(file, data.get("class_ids"), "class")
            ctx.refs_many(file, data.get("species_ids"), "species")
            ctx.requirements(file, data.get("requirements"))
            ctx.action(file, data["action"])
            ctx.duration(file, data.get("casting_time"))
            for cost in data.get("materials", []):
                ctx.ref(file, cost["consumable_id"], "consumable")
            for alt_set in data.get("material_alternatives", []):
                for cost in alt_set:
                    ctx.ref(file, cost["consumable_id"], "consumable")
            ctx.duration(file, data.get("ritual_time"))
            levels = [entry["slot_level"] for entry in data.get("upcast", [])]
            if len(set(levels)) != len(levels) or any(level <= data["level"] for level in levels):
                raise CatalogError(f"{where}: upcast slot levels must be distinct and above base level")
            for entry in data.get("upcast", []):
                ctx.damage_groups(file, entry.get("damage"))
                for group in entry.get("healing", []):
                    ctx.healing(file, group)
                ctx.duration(file, entry.get("duration"))
            if "summon" in data:
                ctx.ref(file, data["summon"]["creature_id"], "creature")
        elif kind == "action":
            ctx.action(file, data)
        elif kind == "effect":
            ctx.effect(file, data)
        elif kind == "resource":
            if "max" not in data and "max_formula" not in data:
                raise CatalogError(f"{where}: resource needs max or max_formula")
        elif kind == "species":
            ctx.member(file, data["size"], {"small", "medium", "large"}, "species size")
            ctx.attr_map(file, data.get("attribute_bonuses"))
            ctx.attr_map(file, data.get("attribute_penalties"))
            ctx.attr_map(file, data.get("ac", {}).get("scaling_attributes"))
            for action in data.get("unarmed_attacks", []):
                ctx.action(file, action)
            for item in data.get("proficiencies", []):
                ctx.proficiency(file, item)
            for sense in data.get("senses", []):
                ctx.member(file, sense["id"], ctx.senses, "sense")
            for feature in data.get("features", []):
                ctx.feature(file, feature)
            ctx.refs_many(file, data.get("feature_ids"), "species_action")
            for innate in data.get("innate_spells", []):
                ctx.ref(file, innate["spell_id"], "spell")
            for cost in data.get("resources", []):
                ctx.ref(file, cost["resource_id"], "resource")
            for entry in data.get("progression", []):
                ctx.progression(file, entry, "species_action")
            ctx.progression_levels(file, data.get("progression", []), "species progression")
            for sub in data.get("subspecies", []):
                ctx.attr_map(file, sub.get("attribute_bonuses"))
                for feature in sub.get("features", []):
                    ctx.feature(file, feature)
                ctx.refs_many(file, sub.get("feature_ids"), "species_action")
                for item in sub.get("proficiencies", []):
                    ctx.proficiency(file, item)
                for sense in sub.get("senses", []):
                    ctx.member(file, sense["id"], ctx.senses, "sense")
                for innate in sub.get("innate_spells", []):
                    ctx.ref(file, innate["spell_id"], "spell")
                for entry in sub.get("progression", []):
                    ctx.progression(file, entry, "species_action")
                ctx.progression_levels(
                    file, sub.get("progression", []),
                    f"subspecies progression {sub.get('slug')}")
        elif kind == "class":
            ctx.member(file, data["category"], ctx.class_categories, "class category")
            for attribute in data.get("recommended_attributes", []):
                ctx.member(file, attribute, ctx.attributes, "attribute")
            ctx.attr_map(file, data.get("attribute_caps"))
            ctx.attr_map(file, data.get("ac", {}).get("scaling_attributes"))
            if data.get("initiative_attribute"):
                ctx.member(file, data["initiative_attribute"], ctx.attributes, "initiative attribute")
            for action in data.get("unarmed_attacks", []):
                ctx.action(file, action)
            for item in data.get("proficiencies", []) + data.get("saving_throws", []) + data.get("multiclass_proficiencies", []):
                ctx.proficiency(file, item)
            for feature in data.get("features", []):
                ctx.feature(file, feature)
            ctx.refs_many(file, data.get("feature_ids"), "class_action")
            for item in data.get("starting_equipment", []):
                ctx.ref(file, item["item_id"], (*ITEM_KINDS, "consumable"))
            ctx.requirements(file, data.get("multiclass_requirements"))
            if data.get("spellcasting"):
                ctx.member(file, data["spellcasting"]["attribute"], ctx.attributes, "spellcasting attribute")
            for cost in data.get("resources", []):
                ctx.ref(file, cost["resource_id"], "resource")
            ctx.progression_levels(file, data["progression"], "class progression",
                                  minimum=1, maximum=CLASS_MAX_LEVEL, exact=True)
            for entry in data["progression"]:
                ctx.progression(file, entry, "class_action")
            for sub in data.get("subclasses", []):
                for feature in sub.get("features", []):
                    ctx.feature(file, feature)
                ctx.refs_many(file, sub.get("feature_ids"), "class_action")
                unlock = sub.get("level", 1)
                ctx.progression_levels(
                    file, sub["progression"], f"subclass progression {sub.get('slug')}",
                    minimum=unlock)
                for entry in sub["progression"]:
                    ctx.progression(file, entry, "class_action")
        elif kind == "class_action":
            owner = ctx.records.get(data["class_id"])
            if owner is None:
                raise CatalogError(f"{where}: missing dependency {data['class_id']!r}")
            if owner[1]["kind"] != "class":
                raise CatalogError(f"{where}: class_action owner must be a class")
            class_data = owner[1]["data"]
            if data.get("subclass_slug"):
                subclass = next((item for item in class_data.get("subclasses", [])
                                 if item["slug"] == data["subclass_slug"]), None)
                if subclass is None:
                    raise CatalogError(
                        f"{where}: unknown subclass {data['subclass_slug']!r}")
                if data["level"] < subclass.get("level", 1):
                    raise CatalogError(f"{where}: class_action level is below the subclass unlock level")
            if "features" in data or "feature_ids" in data:
                raise CatalogError(f"{where}: class_action must not nest features")
            ctx.feature_payload(file, data)
        elif kind == "species_action":
            owner = ctx.records.get(data["species_id"])
            if owner is None:
                raise CatalogError(f"{where}: missing dependency {data['species_id']!r}")
            if owner[1]["kind"] != "species":
                raise CatalogError(f"{where}: species_action owner must be a species")
            species_data = owner[1]["data"]
            if data.get("subspecies_slug"):
                subspecies = next((item for item in species_data.get("subspecies", [])
                                   if item["slug"] == data["subspecies_slug"]), None)
                if subspecies is None:
                    raise CatalogError(
                        f"{where}: unknown subspecies {data['subspecies_slug']!r}")
            if "features" in data or "feature_ids" in data:
                raise CatalogError(f"{where}: species_action must not nest features")
            ctx.feature_payload(file, data)
        elif kind == "background":
            ctx.member(file, data.get("group", ""), ctx.background_groups, "background group")
            ctx.attr_map(file, data.get("attribute_bonuses"))
            ctx.attr_map(file, data.get("attribute_penalties"))
            for item in data.get("proficiencies", []):
                ctx.proficiency(file, item)
            ctx.refs_many(file, data.get("feat_ids"), "feat")
            for feature in data.get("features", []):
                ctx.feature(file, feature)
            for item in data.get("starting_equipment", []):
                ctx.ref(file, item["item_id"], (*ITEM_KINDS, "consumable"))
            ctx.price(file, data.get("starting_currency"))
            for entry in data.get("scaling", []):
                ctx.progression(file, entry)
        elif kind == "feat":
            ctx.member(file, data["category"], ctx.feat_categories, "feat category")
            ctx.requirements(file, data.get("requirements"))
            ctx.attr_map(file, data.get("attribute_bonuses"))
            for item in data.get("modifiers", []):
                ctx.modifier(file, item)
            for effect in data.get("effects", []):
                ctx.effect(file, effect)
            for feature in data.get("features", []):
                ctx.feature(file, feature)
            ctx.refs_many(file, data.get("spell_ids"), "spell")
            ctx.refs_many(file, data.get("resource_ids"), "resource")
            for action in data.get("actions", []):
                ctx.action(file, action)
        elif kind == "recipe":
            for item in data["inputs"]:
                ctx.ref(file, item["item_id"], (*ITEM_KINDS, "consumable"))
            for item in data["results"]:
                ctx.ref(file, item["item_id"], (*ITEM_KINDS, "consumable"))
            if data.get("skill_id"):
                ctx.member(file, data["skill_id"], ctx.skills, "skill")
            if data.get("tool_category"):
                ctx.member(file, data["tool_category"], ctx.tool_categories, "tool category")
            ctx.duration(file, data.get("time"))
        elif kind == "enchantment":
            ctx.requirements(file, data.get("requirements"))
            for item in data.get("modifiers", []):
                ctx.modifier(file, item)
            for effect in data.get("effects", []):
                ctx.effect(file, effect)
            ctx.duration(file, data.get("duration"))

    # Resolve all recorded references against the full index.
    for source_file, target, expected_kind, _executes in ctx.refs:
        if target not in ctx.records:
            raise CatalogError(f"{source_file}: missing dependency {target!r}")
        if target == ctx.records.get(source_file, (None, None))[0] and False:
            pass
        if expected_kind is not None and ctx.records[target][1]["kind"] not in expected_kind:
            raise CatalogError(
                f"{source_file}: {target} must reference kind "
                f"{' or '.join(expected_kind)}")

    # Detect cycles in the object reference graph.
    adjacency = {identifier: [] for identifier in ctx.records}
    for source_file, target, _expected, _executes in ctx.refs:
        source_id = None
        for identifier, (file, _value) in ctx.records.items():
            if str(file.relative_to(ROOT)) == source_file:
                source_id = identifier
                break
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


def validate(allow_missing_tables=False):
    ctx = Context(allow_missing_tables=allow_missing_tables)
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
    # Older local backups stay verifiable with the current code; newly built releases
    # always carry the current format version.
    if release.get("format_version") not in (3, 4) or release.get("ruleset") != "bofa":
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
            _, catalog = validate(allow_missing_tables=True)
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
        print(f"BofA catalog invalid: {exc}", file=sys.stderr)
        return 1
    print(f"validated {len(result[1])} catalog object(s)" if args.command == "validate"
          else f"built {result}" if args.command == "build"
          else f"verified {result['object_count']} catalog object(s)" if args.command == "verify-release"
          else f"restored {result}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
