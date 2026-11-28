"""Validator for Obsidian Second Brain vault, PARA structure, and wikilinks (Task T-04, SDLC 4, SB-1..6)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

WIKILINK_REGEX = re.compile(r"\[\[([a-zA-Z0-9_\-]+)\]\]")
PARA_DIRS = ["inbox", "projects", "areas", "resources", "archive"]


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    brain_dir = root / "brain"

    if not brain_dir.exists():
        print(f"[!] Brain directory not found at {brain_dir}")
        return 1

    errors = []

    # 1. Verify PARA directories
    for d in PARA_DIRS:
        sub = brain_dir / d
        if not sub.exists() or not sub.is_dir():
            errors.append(f"Missing PARA directory: brain/{d}/")

    # 2. Check index.md and log.md
    idx = brain_dir / "index.md"
    if not idx.exists() or idx.stat().st_size == 0:
        errors.append("Missing or empty brain/index.md")

    log = brain_dir / "log.md"
    if not log.exists() or log.stat().st_size == 0:
        errors.append("Missing or empty brain/log.md")

    # 3. Check >= 10 research notes in brain/resources/ (SDLC 7)
    resources_dir = brain_dir / "resources"
    if resources_dir.exists():
        res_notes = list(resources_dir.glob("*.md"))
        if len(res_notes) < 10:
            errors.append(f"brain/resources/ contains only {len(res_notes)} notes; at least 10 required (SDLC 7)")

    # 4. Check for broken wikilinks across all notes
    all_notes = list(brain_dir.rglob("*.md"))
    available_note_names = {p.stem for p in all_notes}
    # Also add known target concepts
    available_note_names.update({"log", "index"})

    for note in all_notes:
        content = note.read_text(encoding="utf-8")
        links = WIKILINK_REGEX.findall(content)
        for link in links:
            if link not in available_note_names:
                errors.append(f"{note.relative_to(root)}: Broken wikilink [[{link}]] (target does not exist)")

    if errors:
        print("[!] Second Brain Validation Errors:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print(f"[OK] Second Brain validated successfully ({len(all_notes)} notes, 0 broken links).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
