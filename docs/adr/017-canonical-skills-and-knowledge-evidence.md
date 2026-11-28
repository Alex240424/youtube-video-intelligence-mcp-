# ADR-017: Skills and knowledge evidence

**Status:** Proposed ratification of observed v1.3.1 behavior (27 November 2026); reconciled in Stage 2 Task 2d. AI-assisted draft; formal team ratification pending.

**Requirements:** SK-1–SK-3, TQ-7, SB-1–SB-6; OPEN-9.

**Context:** Earlier ADR files (ADR-008, ADR-011) and draft skills from prior PRs (`#3`, `#6`, `#9`, `#10`) had conflicting citations and naming typos (`local-ckeck`), and differed on MCP exposure mechanics. This record documents the reconciled Stage 2 skills, MCP resource exposure, native discovery fallbacks, and Second Brain evidence without claiming final team ratification or integrated Stage 3 runtime verification.

## Decision
1. **Five Canonical Skills:** Maintain exactly five canonical skill directories under `skills/`:
   - `skills/brain-ingest/SKILL.md` (cites `[[second-brain-workflow]]`, `[[para-structure]]`)
   - `skills/brain-query/SKILL.md` (cites `[[second-brain-workflow]]`, `[[canonical-mcp-resource-contract]]`)
   - `skills/brain-refine/SKILL.md`
   - `skills/local-check/SKILL.md` (reconciled from duplicate misspelled `skills/local-ckeck/SKILL.md`)
   - `skills/video-to-playlist/SKILL.md` (cites `[[similarity-techniques]]`, `[[prompt-injection]]`, `[[agent-skills-format]]`)
2. **MCP Resource Exposure vs. Historical Proposal:**
   - **Historical proposal (`ADR-008`):** Earlier design notes proposed `resource://skills/<name>` URIs and registering skills as MCP Prompts.
   - **Actual reference server exposure (source inspection):** The reference server exposes skills as MCP resources under `skill://<name>` (alongside `yt-mcp://errors` and `yt-mcp://quota-costs`, per `ADR-011` and `[[canonical-mcp-resource-contract]]`), rather than MCP Prompts or `resource://skills/...` URIs.
   - **Native discovery fallbacks:** Each canonical skill under `skills/<name>/SKILL.md` must have valid YAML frontmatter (`name`, `description`) and at least one distilled `[[wikilink]]` citation verified by `scripts/validate_skills.py`. Hosts that lack native skill discovery or automatic resource attachment must attach or read `skills/<name>/SKILL.md` explicitly rather than assuming automatic discovery.
3. **Workflow Failure & Boundary Rules:**
   - `video-to-playlist` must stop immediately if seed video lookup fails or if `find_similar_videos` returns zero results, without falling back to unrequested topic-only playlist creation.
   - Runtime execution and evaluation of `video-to-playlist` remain scheduled for Stage 3 (`3d`).
4. **Second Brain Traceability:**
   - Maintain PARA folder structure, valid wikilinks (`scripts/validate_brain.py`), zero secrets/personal data (`scripts/secret_scanner.py`), and explicit distinction between historical proposals, observed reference behavior, and unverified runtime execution.

## Consequences and review
- **Reconciled in Task 2d:** All five canonical skill files exist, pass `scripts/validate_skills.py`, cite valid Stage 2 Second Brain notes, and distinguish historical `resource://skills/` + MCP Prompt drafts from the reference server's `skill://<name>` resource contract.
- **Pending / Unresolved:** Formal team ratification of `v1.3.1` ADRs, expansion of ingested note counts toward project targets, and Stage 3 runtime execution/MCP resource integration review remain open.

**Brain Citations:** [[second-brain-workflow]], [[para-structure]], [[canonical-mcp-resource-contract]], [[agent-skills-format]], [[prompt-injection]], [[similarity-techniques]].
