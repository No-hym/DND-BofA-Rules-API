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
KINDS = ("equipment", "consumables", "creatures", "spells", "actions", "effects", "resources")
SINGULAR = {
    "equipment": "equipment", "consumables": "consumable", "creatures": "creature",
    "spells": "spell", "actions": "action", "effects": "effect", "resources": "resource",
}
ZIP_DATE = (1980, 1, 1, 0, 0, 0)
MAX_PACKAGE_SOURCE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_RELEASE_BYTES = 512 * 1024 * 1024
POLICY_FILES = ("combat_rules", "magic_rules", "rest_rules", "proficiency_bonus")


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
                          parse_constant=lambda v: (_ for _ in ()).throw(CatalogError(f"{path}: invalid number {v}")))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise CatalogError(f"{path}: {exc}") from exc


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
            schema = schema[token]
    return target, schema


def matches(value, schema, schema_path: Path, where: str) -> None:
    """Evaluate every JSON Schema keyword used in this repository; reject unknown validation keywords."""
    if not isinstance(schema, dict):
        raise CatalogError(f"{schema_path}: schema must be an object")
    supported = {
        "$schema", "$id", "$defs", "title", "description", "$ref", "type", "enum", "const",
        "pattern", "minLength", "minimum", "maximum", "minProperties", "minItems", "maxItems", "required", "additionalProperties",
        "properties", "items", "uniqueItems", "allOf", "if", "then", "propertyNames",
        "patternProperties",
    }
    unsupported = set(schema) - supported
    if unsupported:
        raise CatalogError(f"{schema_path}: unsupported schema keyword(s): {sorted(unsupported)}")
    if "$ref" in schema:
        target, ref_schema = schema_ref(schema_path, schema["$ref"])
        matches(value, ref_schema, target, where)
    if "allOf" in schema:
        for child in schema["allOf"]:
            matches(value, child, schema_path, where)
    if "if" in schema:
        try:
            matches(value, schema["if"], schema_path, where)
        except CatalogError:
            pass
        else:
            if "then" in schema:
                matches(value, schema["then"], schema_path, where)
    types = schema.get("type")
    if types:
        allowed = types if isinstance(types, list) else [types]
        test = {
            "object": lambda v: isinstance(v, dict), "array": lambda v: isinstance(v, list),
            "string": lambda v: isinstance(v, str), "integer": lambda v: type(v) is int,
            "number": lambda v: type(v) in (int, float), "null": lambda v: v is None,
            "boolean": lambda v: type(v) is bool,
        }
        if any(t not in test for t in allowed):
            raise CatalogError(f"{schema_path}: unsupported type")
        if not any(test[t](value) for t in allowed):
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
        if len(value) < schema.get("minProperties", 0):
            raise CatalogError(f"{where}: too few properties")
        for key in schema.get("required", []):
            if key not in value:
                raise CatalogError(f"{where}: missing {key}")
        properties = schema.get("properties", {})
        patterns = schema.get("patternProperties", {})
        for key, item in value.items():
            if "propertyNames" in schema:
                matches(key, schema["propertyNames"], schema_path, f"{where}: property name {key}")
            if key in properties:
                matches(item, properties[key], schema_path, f"{where}.{key}")
            matched = False
            for pattern, child in patterns.items():
                if re.search(pattern, key):
                    matches(item, child, schema_path, f"{where}.{key}")
                    matched = True
            if key not in properties and not matched and schema.get("additionalProperties", True) is False:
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
            values = [json.dumps(item, sort_keys=True, ensure_ascii=False) for item in value]
            if len(set(values)) != len(values):
                raise CatalogError(f"{where}: duplicate array item")


def check_schema(schema, path: Path):
    """Fail before publication if a schema has a typo, unsupported keyword or broken local $ref."""
    supported = {
        "$schema", "$id", "$defs", "title", "description", "$ref", "type", "enum", "const",
        "pattern", "minLength", "minimum", "maximum", "minProperties", "minItems", "maxItems", "required", "additionalProperties",
        "properties", "items", "uniqueItems", "allOf", "if", "then", "propertyNames",
        "patternProperties",
    }
    if not isinstance(schema, dict):
        raise CatalogError(f"{path}: schema node must be an object")
    unknown = set(schema) - supported
    if unknown:
        raise CatalogError(f"{path}: unsupported schema keyword(s): {sorted(unknown)}")
    if "$ref" in schema:
        schema_ref(path, schema["$ref"])
    for key in ("$defs", "properties", "patternProperties"):
        for child in schema.get(key, {}).values():
            check_schema(child, path)
    for key in ("items", "if", "then", "propertyNames"):
        if key in schema:
            check_schema(schema[key], path)
    for child in schema.get("allOf", []):
        check_schema(child, path)


def catalog_files():
    files = []
    root = ROOT / "catalog"
    if root.exists():
        for entry in root.iterdir():
            if entry.is_symlink() or (entry.name not in KINDS and entry.name != ".gitkeep"):
                raise CatalogError(f"unexpected catalog category: {entry}")
            if entry.name in KINDS and not entry.is_dir():
                raise CatalogError(f"catalog category is not a directory: {entry}")
    for category in KINDS:
        directory = ROOT / "catalog" / category
        for file in sorted(directory.rglob("*")) if directory.exists() else ():
            if file.is_symlink():
                raise CatalogError(f"symlink in catalog: {file}")
            if file.is_file() and file.suffix == ".json":
                files.append((category, file))
            elif file.is_file() and file.name != ".gitkeep":
                raise CatalogError(f"unexpected file in catalog: {file}")
    return files


def validate():
    manifest = read_json(ROOT / "manifest.json")
    schema_path = ROOT / "schemas/common/manifest.schema.json"
    matches(manifest, read_json(schema_path), schema_path, "manifest.json")
    if set(manifest) != {"format_version", "ruleset", "version", "languages", "status", "description"}:
        raise CatalogError("manifest.json: unexpected/missing keys")
    if manifest["format_version"] != 1 or manifest["ruleset"] != "bofa":
        raise CatalogError("manifest.json: incompatible ruleset")
    if not re.fullmatch(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", manifest["version"]):
        raise CatalogError("manifest.json: version must be MAJOR.MINOR.PATCH")
    if manifest["languages"] != ["ru", "en"]:
        raise CatalogError("manifest.json: both languages are required")
    schemas = list((ROOT / "schemas").rglob("*.schema.json"))
    for file in schemas:
        check_schema(read_json(file), file)
    for file in sorted((ROOT / "ruleset").glob("*.json")):
        schema_path = (ROOT / "schemas/ruleset" / f"{file.stem}.schema.json"
                       if file.stem in POLICY_FILES else ROOT / "schemas/common/ruleset.schema.json")
        data = read_json(file)
        matches(data, read_json(schema_path), schema_path, str(file.relative_to(ROOT)))
        if file.stem == "proficiency_bonus":
            expected_level = 1
            for row in data["ranges"]:
                if row["min_level"] != expected_level or row["max_level"] < expected_level:
                    raise CatalogError(f"{file}: proficiency level ranges must be ordered and contiguous")
                expected_level = row["max_level"] + 1
            if expected_level != 21:
                raise CatalogError(f"{file}: approved proficiency progression ends at level 20")
        elif file.stem not in POLICY_FILES:
            ids = [row["id"] for row in data["entries"]]
            if len(ids) != len(set(ids)):
                raise CatalogError(f"{file}: duplicate ruleset ID")
    records = {}
    files = catalog_files()
    for category, file in files:
        value = read_json(file)
        kind = SINGULAR[category]
        schema_file = ROOT / "schemas" / category / f"{kind}.schema.json"
        matches(value, read_json(schema_file), schema_file, str(file.relative_to(ROOT)))
        identifier = value["id"]
        if value["kind"] != kind or not identifier.startswith(f"bofa:{kind}:"):
            raise CatalogError(f"{file}: ID/kind does not match directory")
        if identifier in records:
            raise CatalogError(f"duplicate catalog ID {identifier}: {records[identifier][0]} and {file}")
        records[identifier] = (file, value)
    execution = {}
    for identifier, (file, value) in records.items():
        mechanics = value["mechanics"]
        conditions = {row["id"] for row in read_json(ROOT / "ruleset/conditions.json")["entries"]}
        refs = [(target, None, False) for target in value["references"]]
        for layer in (mechanics, *mechanics.get("variants", [])):
            for key, expected in (("compatible_ids", None), ("effect_ids", "effect"),
                                  ("action_ids", "action"), ("consumable_ids", "consumable"),
                                  ("spell_ids", "spell"), ("resource_ids", "resource"),
                                  ("equipment_ids", "equipment"),
                                  ("passive_effect_ids", "effect"), ("active_action_ids", "action")):
                refs.extend((target, expected, key in ("effect_ids", "action_ids", "spell_ids",
                                                       "passive_effect_ids", "active_action_ids"))
                            for target in layer.get(key, []))
            for key, expected in (("spell_id", "spell"), ("action_id", "action"),
                                  ("attack_action_id", "action")):
                if key in layer:
                    refs.append((layer[key], expected, True))
            for cost in layer.get("resource_costs", []):
                refs.append((cost["resource_id"], "resource", False))
            for cost in layer.get("consumable_costs", []):
                refs.append((cost["consumable_id"], "consumable", False))
            requirements = layer.get("requirements", {})
            refs.extend((target, "equipment", False)
                        for target in requirements.get("required_equipment_ids", []))
            refs.extend((cost["resource_id"], "resource", False)
                        for cost in requirements.get("minimum_resources", []))
            for key in ("required_condition_ids", "forbidden_condition_ids"):
                for condition in requirements.get(key, []):
                    if condition not in conditions:
                        raise CatalogError(f"{file}: unknown condition requirement {condition}")
            for operation in layer.get("operations", []):
                for key, expected in (("resource_id", "resource"), ("creature_id", "creature")):
                    if key in operation:
                        refs.append((operation[key], expected, operation["type"] == "summon_creature"))
                if "condition_id" in operation and operation["condition_id"] not in conditions:
                    raise CatalogError(f"{file}: unknown condition {operation['condition_id']}")
            if (layer.get("duration", {}).get("condition_id") and
                    layer["duration"]["condition_id"] not in conditions):
                raise CatalogError(f"{file}: unknown condition {layer['duration']['condition_id']}")
            for condition in layer.get("condition_immunities", []):
                if condition not in conditions:
                    raise CatalogError(f"{file}: unknown condition immunity {condition}")
            for key in ("on_success_effect_ids", "on_failure_effect_ids"):
                refs.extend((target, "effect", True)
                            for target in layer.get("saving_throw", {}).get(key, []))
        execution[identifier] = []
        for target, expected, executes in refs:
            if target not in records:
                raise CatalogError(f"{file}: missing dependency {target!r}")
            if target == identifier:
                raise CatalogError(f"{file}: self dependency {target!r}")
            if expected is not None and records[target][1]["kind"] != expected:
                raise CatalogError(f"{file}: {target} must reference {expected}")
            if executes:
                execution[identifier].append(target)
        if value["kind"] == "spell":
            schools = {row["id"] for row in read_json(ROOT / "ruleset/spell_schools.json")["entries"]}
            if mechanics["school"] not in schools:
                raise CatalogError(f"{file}: unknown school {mechanics['school']}")
            levels = [entry["slot_level"] for entry in mechanics.get("upcast", [])]
            if len(set(levels)) != len(levels) or any(level <= mechanics["level"] for level in levels):
                raise CatalogError(f"{file}: upcast slot levels must be distinct and above base level")
            base_groups = {group["id"] for group in
                           records[mechanics["action_id"]][1]["mechanics"].get("damage", [])}
            for override in mechanics.get("upcast", []):
                ids = [group["id"] for group in override.get("damage", [])]
                if len(ids) != len(set(ids)) or any(group_id not in base_groups for group_id in ids):
                    raise CatalogError(f"{file}: upcast damage groups must identify distinct base groups")
                if (override.get("duration", {}).get("condition_id") and
                        override["duration"]["condition_id"] not in conditions):
                    raise CatalogError(f"{file}: unknown upcast duration condition")
        damage_groups = list(mechanics.get("damage", []))
        for operation in mechanics.get("operations", []):
            damage_groups.extend(operation.get("damage", []))
        group_ids = [group["id"] for group in damage_groups]
        if len(group_ids) != len(set(group_ids)):
            raise CatalogError(f"{file}: duplicate damage group ID")
        if value["kind"] == "creature":
            variants = [row["slug"] for row in mechanics.get("variants", [])]
            if len(variants) != len(set(variants)):
                raise CatalogError(f"{file}: duplicate creature variant slug")
        if value["kind"] == "consumable":
            category = mechanics["category"]
            compatible = mechanics.get("compatible_ids", [])
            expected = {"weapon": "equipment", "spell": "spell"}.get(category)
            for target in compatible:
                if expected and records[target][1]["kind"] != expected:
                    raise CatalogError(f"{file}: {category} consumable must reference {expected}")
                if category == "weapon" and records[target][1]["mechanics"]["category"] != "weapon":
                    raise CatalogError(f"{file}: weapon consumable must reference a weapon")
            if mechanics.get("damage_changes") and category != "weapon":
                raise CatalogError(f"{file}: damage changes require a weapon consumable")
            for change in mechanics.get("damage_changes", []):
                if not compatible:
                    raise CatalogError(f"{file}: damage change requires explicit compatible IDs")
                for target in compatible:
                    linked = records[target][1]["mechanics"]
                    action_id = linked.get("attack_action_id") or linked.get("action_id")
                    if not action_id or action_id not in records:
                        raise CatalogError(f"{file}: compatible {target} has no action")
                    groups = records[action_id][1]["mechanics"].get("damage", [])
                    existing = {group["id"] for group in groups}
                    if change["operation"] == "replace" and change["replaces_group_id"] not in existing:
                        raise CatalogError(f"{file}: missing damage group {change['replaces_group_id']} on {target}")
                    if change["operation"] == "add" and change["group"]["id"] in existing:
                        raise CatalogError(f"{file}: added damage group ID already exists on {target}")
    visiting, visited = set(), set()

    def visit(identifier):
        if identifier in visiting:
            raise CatalogError(f"cyclic execution dependency at {identifier}")
        if identifier in visited:
            return
        visiting.add(identifier)
        for target in execution[identifier]:
            visit(target)
        visiting.remove(identifier)
        visited.add(identifier)

    for identifier in execution:
        visit(identifier)
    return manifest, files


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
    """Group complete object files; never split a JSON object across release assets."""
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
    if release.get("format_version") != 1 or release.get("ruleset") != "bofa":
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
        if not isinstance(name, str) or not re.fullmatch(
            rf"bofa-{group}-[a-zA-Z0-9.-]+\.zip", name
        ):
            raise CatalogError(f"{path}: unsafe package filename")
        package_path = path.parent / name
        if package_path.is_symlink() or not package_path.is_file():
            raise CatalogError(f"{path}: missing or unsafe package {name}")
        data = package_path.read_bytes()
        if len(data) != info["size_bytes"] or hashlib.sha256(data).hexdigest() != info["sha256"]:
            raise CatalogError(f"{path}: corrupt package {name}")
        with zipfile.ZipFile(package_path) as archive:
            listed = archive.infolist()
            if len(listed) + len(entries) > 100_000 or sum(item.file_size for item in listed) + total_expanded > MAX_TOTAL_RELEASE_BYTES:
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
    # Verify the independently downloaded bundle, not only its checksums.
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
    for kind in KINDS:
        selected = [file for category, file in catalog if category == kind]
        for number, chunk in enumerate(shards(selected), start=1):
            groups[f"{kind}-{number:03d}"] = chunk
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
