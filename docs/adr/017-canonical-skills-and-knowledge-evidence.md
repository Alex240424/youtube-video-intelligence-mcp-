# ADR-017: Skills and knowledge evidence

**Status:** Proposed ratification of observed v1.3.1 behavior (27 November 2026); reconciled in Stage 2 Task 2d. AI-assisted draft; formal team ratification pending.

**Requirements:** SK-1–SK-3, TQ-7, SB-1–SB-6; OPEN-9.

**Context:** Earlier ADR files (such as ADR-008 and ADR-011) and draft skills from prior PRs (`#3`, `#6`, `#9`, `#10`) had varying citations, naming typos (`local-ckeck`), and un-reconciled notes. This record documents the reconciled skills and Second Brain evidence without claiming final team ratification or Stage 3 runtime execution verification.

## Decision
1. **Five Canonical Skills:** Maintain exactly five canonical skill directories under `skills/`:
   - `skills/brain-ingest/SKILL.md`
   - `skills/brain-query/SKILL.md`
   - `skills/brain-refine/SKILL.md`
   - `skills/local-check/SKILL.md` (replacing misspelled `skills/local-ckeck/SKILL.md`)
   - `skills/video-to-playlist/SKILL.md`
2. **Skill Reconciliation & Citations:** Reconcile existing skill drafts by preserving useful content, removing misspelled duplicate paths (`local-ckeck`), enforcing YAML frontmatter (`name`, `description`) and `[[wikilink]]` citations validated by `scripts/validate_skills.py`.
3. **Resource Exposure & Native Discovery Limits:** Where native skill discovery or automatic MCP resource attachment is unavailable or incomplete in a client, skills must remain directly inspectable in `skills/<name>/SKILL.md` and explicitly attachable/referenced rather than assuming automatic host discovery.
4. **Knowledge Evidence & Boundaries:** Maintain PARA organization, wikilink integrity (`scripts/validate_brain.py`), and source attribution; `video-to-playlist` stops on seed failure or zero similar results and its runtime execution review remains in Stage 3 (`3d`).

## Consequences and review
- **Reconciled in Task 2d:** All five canonical skill paths exist and pass `scripts/validate_skills.py`; `scripts/validate_brain.py` and `scripts/secret_scanner.py` are used to check knowledge integrity and sensitive data.
- **Pending / Unresolved:** Formal team ratification of `v1.3.1` ADRs, expansion of ingested note counts as required by project goals, and runtime skill execution/MCP resource verification in Stage 3 remain pending.

**Brain Citations:** [[second-brain-workflow]], [[para-structure]], [[agent-skills-format]], [[prompt-injection]], [[similarity-techniques]].
