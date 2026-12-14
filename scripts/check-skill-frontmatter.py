#!/usr/bin/env python3
"""Checks the frontmatter of skills/swagger-to-client/SKILL.md.

Why: on 2026-12-08 a ': ' inside the description broke YAML parsing, and the skills CLI
skipped the skill without failing the command ("No valid skills found").

Checks:
  - the file starts with a '---' frontmatter block that parses as YAML (PyYAML)
  - the keys are exactly: name, description
  - name == 'swagger-to-client'
  - description is a non-empty string of at most 1024 characters

Usage (from the repository root or anywhere):
  python3 scripts/check-skill-frontmatter.py [path/to/SKILL.md]
Without an argument it checks skills/swagger-to-client/SKILL.md in this repository.
Exit code 0 when every check passes, 1 otherwise.
"""
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML is not available (python3 -c 'import yaml' failed)")
    sys.exit(1)

ROOT = Path(__file__).resolve().parents[1]
path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "skills" / "swagger-to-client" / "SKILL.md"

errors = []
text = path.read_text(encoding="utf-8")
lines = text.split("\n")
if not lines or lines[0].strip() != "---":
    errors.append("the file does not start with a '---' frontmatter line")
    data = None
else:
    try:
        end = lines.index("---", 1)
    except ValueError:
        end = None
        errors.append("no closing '---' line for the frontmatter")
    data = None
    if end is not None:
        try:
            data = yaml.safe_load("\n".join(lines[1:end]))
        except yaml.YAMLError as e:
            errors.append(f"YAML parse error: {e}")

if data is not None:
    if not isinstance(data, dict):
        errors.append("frontmatter is not a mapping")
    else:
        keys = set(data)
        if keys != {"name", "description"}:
            errors.append(f"keys must be exactly name, description; found: {sorted(keys)}")
        if data.get("name") != "swagger-to-client":
            errors.append(f"name must be 'swagger-to-client'; found: {data.get('name')!r}")
        desc = data.get("description")
        if not isinstance(desc, str) or not desc.strip():
            errors.append("description must be a non-empty string")
        elif len(desc) > 1024:
            errors.append(f"description is {len(desc)} characters; the limit is 1024")

if errors:
    for e in errors:
        print(f"FAIL: {e}")
    sys.exit(1)
print(f"OK: {path.name} name={data['name']} description={len(data['description'])} chars")
