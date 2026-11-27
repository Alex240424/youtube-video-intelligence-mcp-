---
name: brain-refine
description: Refine, deduplicate, format, and organize raw notes from inbox into PARA directories with bidirectional wikilinks.
---

# Brain Refine Skill

## Overview
This skill moves notes from `brain/inbox/` into the appropriate PARA structure (`projects/`, `areas/`, `resources/`, `archive/`), ensuring that concepts are distilled, duplicates are merged, and bidirectional `[[wikilinks]]` are maintained.

## Required Steps
1. **Categorize Note:**
   - Determine if the note belongs to Projects (deadlines/reviews), Areas (ongoing quality/security), Resources (reusable domain concepts), or Archive.
2. **Distill Concepts:**
   - Summarize equations, algorithms, or API specifications into concise, clear markdown sections.
3. **Establish Cross-Links:**
   - Use `[[wikilink]]` syntax to link related notes (e.g. `[[quota-costs]]`, `[[similarity-techniques]]`).
4. **Update Indexes:**
   - Add reference link to `brain/index.md`.
5. **Log Operation:**
   - Record the refinement in `brain/log.md`.

## Distilled Note Citation
This skill cites and complies with [[agent-skills-format]] and [[prompt-injection]].

## Required duplicate and link checks
- Identify duplicates by concept and source; merge complementary information into a canonical note, preserving provenance. Do not delete unique material. Repair broken wikilinks only when the intended target is established; otherwise flag for review.
- Verify reciprocal links for new related concepts and update the index. Run `python scripts/validate_brain.py` and record output. Use a scratch copy for destructive evaluation scenarios. Never modify unrelated files or claim success without inspecting changes.
- Human review and a reviewed PR are required before merging.

[[para-structure]] [[second-brain-workflow]]
