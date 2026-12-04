#!/usr/bin/env python3
"""Validate every schema and document with a standard Draft 2020-12 validator.

Requires the ``jsonschema`` dependency from ``requirements-validation.txt``.
Structural-only checks; semantic reference/enum checks live in bofa_catalog.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, RefResolver

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from bofa_catalog import KINDS, ENUM_TABLES  # noqa: E402


def load_schema(path: Path):
    schema = json.loads(path.read_text(encoding="utf-8"))
    # Resolve local references against file URIs; ``$id`` is identification only.
    schema.pop("$id", None)
    return schema


def main():
    schema_files = sorted((ROOT / "schemas").rglob("*.schema.json"))
    store = {str(p.resolve().as_uri()): load_schema(p) for p in schema_files}

    errors = 0

    for path in schema_files:
        try:
            Draft202012Validator.check_schema(load_schema(path))
        except Exception as exc:  # noqa: BLE001
            print(f"{path}: invalid schema: {exc}", file=sys.stderr)
            errors += 1

    def validate(data_path: Path, schema_rel: str):
        nonlocal errors
        schema_path = ROOT / schema_rel
        schema = load_schema(schema_path)
        resolver = RefResolver(base_uri=schema_path.resolve().as_uri(), referrer=schema, store=store)
        validator = Draft202012Validator(schema, resolver=resolver)
        try:
            validator.validate(json.loads(data_path.read_text(encoding="utf-8")))
        except Exception as exc:  # noqa: BLE001
            print(f"{data_path}: {exc}", file=sys.stderr)
            errors += 1

    validate(ROOT / "manifest.json", "schemas/common/manifest.schema.json")

    for path in sorted((ROOT / "ruleset").glob("*.json")):
        if path.stem in ENUM_TABLES:
            validate(path, "schemas/common/ruleset.schema.json")

    for path in sorted((ROOT / "catalog").rglob("*.json")):
        directory = path.relative_to(ROOT / "catalog").parts[0]
        kind = KINDS[directory]
        validate(path, f"schemas/{directory}/{kind}.schema.json")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
