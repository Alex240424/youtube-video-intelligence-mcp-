---
title: second-brain-workflow
tags: [sdlc, brain, para]
record_status: historical-metadata-incomplete
---

# Second Brain Workflow for YouTube Video Intelligence

## Overview
This workflow governs how research findings, design decisions, and operational knowledge are captured and organized within the brain/ vault following the PARA structure.

## Roles and Responsibilities
- **AI Agent (Antigravity):** Captures research notes to `brain/resources/`, logs experiments to `brain/projects/`, and links from skills/SPEC references using wikilinks.
- **Team:** Reviews notes during design reviews and archives stale notes to `brain/archive/`.

## Workflow Steps
1. **Capture:** New findings or external research go into `brain/inbox/` as short notes.
2. **Distil:** Process each inbox note into one of PARA: projects, areas, resources, or archive.
3. **Link:** Every distilled note contains at least one wikilink to a related concept.
4. **Cite:** Every SKILL.md must cite at least one brain resource wikilink (SB-3).
5. **Validate:** `python scripts/validate_brain.py` checks structure, links, and minimum resource counts.

## Related Concepts
[[para-structure]] [[agent-skills-format]] [[local-check]] [[prompt-injection]]
