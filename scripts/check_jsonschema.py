#!/usr/bin/env python3
"""Cross-check every data document with a full Draft 2020-12 JSON Schema validator."""

from __future__ import annotations

import sys

try:
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
except ImportError as exc:
    raise SystemExit("Install validation dependencies: python -m pip install -r requirements-validation.txt") from exc

from bofa_catalog import ROOT, SINGULAR, POLICY_FILES, catalog_files, read_json

BASE = "https://github.com/No-hym/DND-BofA-Rules-API/schemas/"


def main():
    schema_files = sorted((ROOT / "schemas").rglob("*.schema.json"))
    registry = Registry()
    loaded = {}
    for path in schema_files:
        uri = BASE + path.relative_to(ROOT / "schemas").as_posix()
        schema = dict(read_json(path))
        schema.setdefault("$id", uri)
        Draft202012Validator.check_schema(schema)
        loaded[path] = schema
        registry = registry.with_resource(uri, Resource.from_contents(schema))
    checked = 0
    manifest_schema = ROOT / "schemas/common/manifest.schema.json"
    Draft202012Validator(loaded[manifest_schema], registry=registry).validate(
        read_json(ROOT / "manifest.json")
    )
    checked += 1
    release_path = ROOT / "dist/manifest.json"
    if release_path.exists():
        release_schema = ROOT / "schemas/common/release.schema.json"
        Draft202012Validator(loaded[release_schema], registry=registry).validate(
            read_json(release_path)
        )
        checked += 1
    for path in sorted((ROOT / "ruleset").glob("*.json")):
        schema_path = (ROOT / "schemas/ruleset" / f"{path.stem}.schema.json"
                       if path.stem in POLICY_FILES else ROOT / "schemas/common/ruleset.schema.json")
        Draft202012Validator(loaded[schema_path], registry=registry).validate(read_json(path))
        checked += 1
    for category, path in catalog_files():
        schema_path = ROOT / "schemas" / category / f"{SINGULAR[category]}.schema.json"
        Draft202012Validator(loaded[schema_path], registry=registry).validate(read_json(path))
        checked += 1
    category_for = {singular: plural for plural, singular in SINGULAR.items()}
    for path in sorted((ROOT / "examples").glob("*.json")):
        example = read_json(path)
        kind = example["kind"]
        schema_path = ROOT / "schemas" / category_for[kind] / f"{kind}.schema.json"
        Draft202012Validator(loaded[schema_path], registry=registry).validate(example)
        checked += 1
    print(f"Draft 2020-12 validated {len(schema_files)} schemas and {checked} data documents")


if __name__ == "__main__":
    sys.exit(main())
