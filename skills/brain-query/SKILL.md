---
name: brain-query
description: Query the Obsidian second brain to answer technical questions, retrieve design decisions, and draft ADRs or specifications.
---

# Brain Query Skill

## Overview
This skill provides instructions for querying the Second Brain to answer architectural questions, support decision-making, verify compliance against constraints, or draft ADRs and test cases.

## Required Steps
1. **Identify Query Targets:**
   - Scan `brain/index.md` and related notes in `brain/resources/` for matching topics.
2. **Retrieve Context:**
   - Follow bidirectional `[[wikilinks]]` to collect all interrelated concepts and constraints.
3. **Formulate Grounded Response:**
   - Answer the question strictly citing facts from the notes.
   - If drafting an ADR or requirement, explicitly cite the relevant note (e.g. `[[oauth-scopes]]`, `[[quota-costs]]`).
4. **Log Search:**
   - If novel insights or missing information are discovered, log an entry in `brain/log.md`.

## Distilled Note Citation
This skill cites and complies with [[agent-skills-format]] and [[mcp-spec-2024-11-05]].

## Current evidence discipline
- Prefer current-version clarifications over historical notes. Cite exact note names and supporting source paths; separate supported facts from unknowns. Do not invent issue IDs, PRs, approvals or measured results.
- If the client cannot read local files, request the relevant note attachments. The MCP skill resource is instructions, not unrestricted filesystem access.
- Log novel insights or missing evidence; if read-only, return a proposed log entry instead of claiming it was written. For ADR/SRS drafts, label decisions requiring team review.

[[canonical-mcp-resource-contract]] [[second-brain-workflow]]
