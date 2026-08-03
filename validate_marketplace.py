#!/usr/bin/env python3
"""
validate_marketplace.py
=======================
Validates a Claude Code / Claude Desktop Plugin Marketplace before publishing.

Checks:
  1. marketplace.json is valid JSON
  2. Required top-level fields exist ($schema, name, version, description, owner, plugins)
  3. Each plugin entry has name, description, source, category
  4. Each plugin's source path resolves to a folder containing SKILL.md
  5. No duplicate plugin names

Usage:
  python3 validate_marketplace.py                      # uses .claude-plugin/marketplace.json
  python3 validate_marketplace.py path/to/marketplace.json
"""

import json
import sys
import os
from pathlib import Path

REQUIRED_TOP_LEVEL = {"$schema", "name", "version", "description", "owner", "plugins"}
REQUIRED_PLUGIN = {"name", "description", "source", "category"}


def validate(marketplace_path: Path) -> int:
    errors = []
    warnings = []
    total = 0

    # 1. Valid JSON
    try:
        data = json.loads(marketplace_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"❌ INVALID JSON in {marketplace_path}: {e}")
        return 1

    # 2. Top-level fields
    for field in REQUIRED_TOP_LEVEL:
        if field not in data:
            errors.append(f"Missing top-level field: '{field}'")

    if data.get("$schema") != "https://anthropic.com/claude-code/marketplace.schema.json":
        warnings.append(
            "$schema is not the official marketplace schema URL"
        )

    if "plugins" not in data or not isinstance(data["plugins"], list):
        errors.append("'plugins' must be a non-empty array")
    else:
        total = len(data["plugins"])
        print(f"✓ Found {total} plugins")

    # 3 & 5. Plugin entries + duplicate names
    seen_names = set()
    root = marketplace_path.parents[1]  # repo root (parent of .claude-plugin)
    for i, plugin in enumerate(data.get("plugins", [])):
        name = plugin.get("name", f"<unnamed #{i}>")
        for field in REQUIRED_PLUGIN:
            if field not in plugin:
                errors.append(f"Plugin '{name}' missing required field: '{field}'")

        if name in seen_names:
            errors.append(f"Duplicate plugin name: '{name}'")
        seen_names.add(name)

        # 4. Source path exists and contains SKILL.md
        source = plugin.get("source", "")
        if source:
            path = (root / source).resolve()
            if not path.is_dir():
                errors.append(f"Plugin '{name}': source path does not exist: {source}")
            elif not (path / "SKILL.md").is_file():
                errors.append(f"Plugin '{name}': no SKILL.md found in {source}")
            else:
                print(f"  ✓ {name:<40} -> {source}/SKILL.md")

    # Report
    print()
    if warnings:
        for w in warnings:
            print(f"⚠  {w}")
    if errors:
        for e in errors:
            print(f"❌ {e}")
        print(f"\nValidation FAILED with {len(errors)} error(s).")
        return 1

    print(f"✅ VALID: {total} plugins, all paths resolve to SKILL.md, no duplicates.")
    return 0


if __name__ == "__main__":
    default = Path(__file__).parent / ".claude-plugin" / "marketplace.json"
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    if not target.is_file():
        print(f"❌ File not found: {target}")
        sys.exit(1)
    sys.exit(validate(target))
