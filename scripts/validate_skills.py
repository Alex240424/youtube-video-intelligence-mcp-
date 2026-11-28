"""Validator for Agent Skills (SKILL.md) conforming to agentskills.io (Task T-04, SDLC 4)."""

from __future__ import annotations

import re
import sys
from pathlib import Path
import yaml

NAME_REGEX = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
WIKILINK_REGEX = re.compile(r"\[\[([a-zA-Z0-9_\-]+)\]\]")


def validate_skill_file(skill_file: Path) -> list[str]:
    errors = []
    folder_name = skill_file.parent.name
    content = skill_file.read_text(encoding="utf-8")

    # 1. Frontmatter extraction
    if not content.startswith("---"):
        return [f"{skill_file}: Missing starting YAML frontmatter delimiter (---)"]

    parts = content.split("---", 2)
    if len(parts) < 3:
        return [f"{skill_file}: Malformed YAML frontmatter"]

    frontmatter_raw = parts[1]
    body = parts[2]

    try:
        data = yaml.safe_load(frontmatter_raw)
    except Exception as e:
        return [f"{skill_file}: YAML parse error in frontmatter: {e}"]

    if not isinstance(data, dict):
        return [f"{skill_file}: Frontmatter must be a dictionary"]

    # 2. Check name
    name = data.get("name")
    if not name or not isinstance(name, str):
        errors.append(f"{skill_file}: Missing or non-string 'name' in frontmatter")
    else:
        if not NAME_REGEX.match(name):
            errors.append(f"{skill_file}: Skill name '{name}' is not valid kebab-case")
        if name != folder_name:
            errors.append(f"{skill_file}: Skill name '{name}' does not match directory '{folder_name}'")

    # 3. Check description
    desc = data.get("description")
    if not desc or not isinstance(desc, str) or len(desc.strip()) < 10:
        errors.append(f"{skill_file}: Missing or too short 'description' in frontmatter")

    # 4. Check for brain note citation (SB-3: Every skill shall cite at least one distilled note)
    wikilinks = WIKILINK_REGEX.findall(body)
    if not wikilinks:
        errors.append(f"{skill_file}: Skill body must cite at least one distilled brain note using [[wikilink]] (SB-3)")

    return errors


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    skills_dir = root / "skills"
    if not skills_dir.exists():
        print(f"[!] Skills directory not found at {skills_dir}")
        return 1

    all_errors = []
    skill_files = list(skills_dir.glob("*/SKILL.md"))
    if not skill_files:
        print(f"[!] No SKILL.md files found in {skills_dir}")
        return 1

    for sf in skill_files:
        errs = validate_skill_file(sf)
        all_errors.extend(errs)

    if all_errors:
        print("[!] SKILL.md Validation Errors:")
        for e in all_errors:
            print(f"  - {e}")
        return 1

    print(f"[OK] Validated {len(skill_files)} SKILL.md file(s) successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
