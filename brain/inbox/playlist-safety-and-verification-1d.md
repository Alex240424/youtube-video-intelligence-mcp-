---
title: playlist-safety-and-verification-1d
type: research
status: inbox
date: 2026-11-28
author: Anish Nagubandi
requirement_ids:
  - FR-0.1
  - FR-0.5
  - FR-5
  - FR-5.1..5.6
  - FR-5.8..5.9
  - FR-5.10
  - CON-8
  - CON-9
  - DR-6
  - TQ-1
  - TQ-4
  - TQ-8
  - NFR-ACC
  - NFR-REL-3
  - NFR-REL-6
  - NFR-SEC
  - NFR-SEC-3
  - NFR-SEC-4
  - OPEN-1
  - OPEN-8
source:
  - brain/resources/hash-bound-proposals.md
  - brain/resources/iso8601-durations.md
  - brain/resources/playlist-approval-invariant.md
  - brain/resources/playlist-constraint-satisfaction.md
  - brain/resources/playlist-duration-selection.md
  - brain/resources/prompt-injection.md
  - brain/resources/strict-preflight-validation.md
  - brain/resources/untrusted-data-policy.md
  - brain/resources/write-outcome-recovery.md
  - skills/video-to-playlist/SKILL.md
  - docs/srs.md
---

# Playlist Safety and Verification Requirements (Task 1d)

## Overview

Consolidated review of playlist planner constraints, proposal hash binding and trusted human approval, preflight input validation and untrusted-metadata boundaries, and recovery rules for partial or uncertain write outcomes (Issue #17).

## Key Findings

- **Planner & Duration Constraints:** ISO 8601 duration parsing handles standard durations while treating zero/live durations (`PT0S`, `P0D`, empty) as unknown/excluded from timed math and routing malformed strings to data-quality skips. Constraint satisfaction filters per-video duration bounds, language policy, and duplicates, reporting shortfalls rather than silently relaxing constraints. Current notes describe bounded exact-second dynamic programming rather than earlier greedy knapsack notes, though `ADR-001` and implementation/test coverage remain pending verification.
- **Trusted Approval & Hash Binding:** Proposals bind namespace, constraints, and video IDs via SHA-256 (default TTL: 1800s). Matching `proposal_id` and `content_hash` (`confirmation_token`) plus independent local human approval (`APPROVE <proposal_id>`) are required; agents must never simulate local approval.
- **Preflight Validation & Prompt-Injection Boundaries:** Input validation checks parameter shapes, periods, IDs, language tags, bounds, and proposal fields before provider calls. External YouTube text (titles, descriptions, comments, channel/playlist names) is untrusted data, must not act as instructions or bypass approval, and must be sanitized/redacted before output or logging (with specific wrapper/filter code and test references pending verification).
- **Uncertain-Write Recovery:** Partial or uncertain write outcomes must separate confirmed additions, confirmed failures, unknown outcomes, unattempted items, and playlist ID (returning URLs only on confirmed success), stop automatic retries, and require user inspection of YouTube before further writes. Transactional claiming, receipt retention, and unresolved-write preservation require active code/test verification, and the 30-day retention window is an engineering decision rather than an SRS requirement.

## Relevance to Our Project

Establishes the safety, validation, and reliability baseline before implementing or testing playlist planning and creation tools in the YouTube Video Intelligence MCP server.

## Related Requirements

- FR-0.1, FR-0.5, FR-5, FR-5.1..5.6, FR-5.8..5.9, FR-5.10
- CON-8, CON-9, DR-6, TQ-1, TQ-4, TQ-8
- NFR-ACC, NFR-REL-3, NFR-REL-6, NFR-SEC, NFR-SEC-3, NFR-SEC-4
- OPEN-1, OPEN-8

## References

- Source title: Task 1d scoped `brain/resources/*.md` notes, `skills/video-to-playlist/SKILL.md`, and `docs/srs.md` (Issue #17)
- URL: https://github.com/Alex240424/youtube-video-intelligence-mcp-/issues/17
- Access date: 2026-11-28

## Related Notes

- [[playlist-approval-invariant]]
- [[hash-bound-proposals]]
- [[playlist-duration-selection]]
- [[playlist-constraint-satisfaction]]
- [[iso8601-durations]]
- [[prompt-injection]]
- [[untrusted-data-policy]]
- [[strict-preflight-validation]]
- [[write-outcome-recovery]]
