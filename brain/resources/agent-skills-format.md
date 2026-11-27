---
title: agent-skills-format
tags: [historical]
record_status: historical-metadata-incomplete
---
# Agent Skills Specification (`agentskills.io`)

**Requirement Trace:** SK-1.1, SK-2.1, SK-3.1, SDLC 3, SDLC 4  
**Related Notes:** [[local-check]]

## Format Standards
An Agent Skill is packaged as an isolated folder containing a mandatory `SKILL.md` file.

### YAML Frontmatter
The `SKILL.md` must begin with YAML frontmatter containing:
```yaml
---
name: <kebab-case-identifier>
description: <concise-description-of-workflow>
---
```

### Content Structure
1. **Overview & Goal:** State the objective and prerequisite tools.
2. **Step-by-Step Instructions:** Enumerated sequential steps with explicit stop/confirmation checkpoints where applicable.
3. **Safety and Fallback Rules:** Specific directives on handling errors, cancellations, and prompt injections.
4. **Citations:** Must cite at least one distilled second-brain note (using wikilink syntax).

## Skills Maintained in This Project
- `video-to-playlist`: 5-step end-to-end video curation workflow with confirmation gate.
- `local-check`: 5-step local verification and health check.
- `brain-ingest`: Ingest new research and external facts into the second brain.
- `brain-refine`: Refactor, deduplicate, and cross-link second brain notes.
- `brain-query`: Query the second brain to draft architecture, ADRs, and answers.
