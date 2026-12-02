# ADR-008: Agent Skills Packaging and MCP Discovery

**Status:** Accepted\
**Date:** 2026-11-07\
**Deciders:** Team\
**AI assistance:** Antigravity (drafting assistance)\
**Requirements Trace:** D-8, OPEN-9, SK-1, SK-2, SK-3\
**Distilled Brain Notes:** [[agent-skills-format]]

## Context
The project requires maintaining Agent Skills (`video-to-playlist`, `local-check`, `brain-ingest`, etc.). Project PDFs specify both that skills are exposed by the server and validated as file folders in the repository.

## Decision
1. **Dual Exposure Strategy:**
   - **Repository Level:** All skills exist as distinct directories under `skills/<skill-name>/SKILL.md` conforming strictly to the `agentskills.io` specification. This allows IDEs, developers, and CI linters to inspect and validate them directly.
   - **MCP Server Level:** The MCP server loads all skill definitions from `skills/` upon startup and registers them as MCP Prompts and Resources (e.g. `resource://skills/video-to-playlist`), allowing connected LLM clients to read the full procedural instructions dynamically.

## Consequences
- Positive: Satisfies both developer workflow requirements and autonomous AI client discovery.
- Negative: Requires maintaining synchronization between skill folder files and server resource registrations.
