# ADR-011: Skills Packaging, MCP Resources, and Skill Validation

**Status:** Accepted\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** OPEN-16 (R-3 refinement)\
**Affected Specs:** L6, L7\
**Distilled Brain Notes:** [[agent-skills-format]]

## Context
Agent skills must be discoverable and verifiable. MCP 2024-11-05 resources protocol provides a standard mechanism. The validator must enforce content requirements before merging.

## Decision
1. **Skill format:** Each skill lives in `skills/<name>/SKILL.md` with YAML frontmatter (`name`, `description`) and at least one `[[wikilink]]` citation.
2. **MCP Resources:** Skills are exposed as `skill://name` resources via `resources/list` and `resources/read`.
3. **Special resources:** `yt-mcp://errors` (error catalog) and `yt-mcp://quota-costs` (live quota table from config) are exposed as R-3 refinements.
4. **CI validation:** `scripts/validate_skills.py` and `scripts/validate_brain.py` run on every PR.

## Consequences
- Positive: Real-time discovery of skill instructions from MCP host.
- Negative: Skills must be regenerated if they fall out of sync with SPEC changes.
