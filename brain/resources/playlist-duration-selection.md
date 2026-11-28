---
title: playlist-duration-selection
date: 2026-11-27
authors: [ChatGPT, Anish Nagubandi]
tags: [playlist, algorithms, duration-selection, phase5]
---

# Playlist Duration Selection

**Requirement Trace:** FR-5.1..5.6, SK-1.3, NFR-ACC, OPEN-1, ADR-001 (referenced; verify location)
**Sources:** `brain/resources/playlist-constraint-satisfaction.md`, `src/yt_mcp/core/planner.py` (`select_playlist`), `src/yt_mcp/services/planner.py`, `config.toml` (`[planner]`), `docs/v1_2_release_report.md`
**Evidence Status:** Design claim and reference source pointers recorded; verify implementation and test coverage in the active repository.

## Purpose

Document the bounded exact-second playlist duration-selection design and its verification status.

## Current Design Claim

* Selection uses a **bounded exact-second dynamic program** rather than the historical greedy knapsack approach documented in `playlist-constraint-satisfaction.md`.
* The planner filters candidates by minimum and maximum per-video duration, language policy, and topic coverage, then selects a feasible subset near the target total duration (default tolerance: **10%**).
* Unmet required constraints block playlist creation rather than silently relaxing bounds.

## Selection Constraints

1. **Per-video duration:** Each selected video must respect the configured minimum and maximum video length.
2. **Language:** Selected videos must satisfy the requested language policy. Unknown languages are allowed only when explicitly configured.
3. **Total duration:** Selection must respect the requested total duration and its permitted tolerance (default 10%).
4. **Relevance & topic coverage:** Candidate relevance and topic coverage are considered when selecting videos.
5. **Deduplication:** Candidate videos must not be selected more than once.

## Verification Status & Limitations

* **Recorded demo baseline:** Reference notes record a demo selecting 1,750 seconds for a 1,800-second target from two eligible fixture videos.
* **Metadata limitations:** YouTube metadata cannot certify spoken language accuracy or curriculum quality; actual planning quality depends on the candidate pool.
* **Pending local verification:** Confirm in the active repository that `ADR-001`, `src/yt_mcp/core/planner.py` (`select_playlist`), and unit/integration tests exist and cover:
  * Dynamic programming state representation, optimization objective, and tie-breaking rules.
  * Tolerance handling and complexity bounds.
  * Failure behavior when no feasible selection exists.

## Next Verification Actions

1. Locate `ADR-001` and inspect `src/yt_mcp/core/planner.py` (`select_playlist`) and `config.toml` (`[planner]`).
2. Verify test coverage for exact duration, max video length, language restrictions, and infeasible selections.
3. Update this note with verified code and test results.

## Related Notes

[[playlist-constraint-satisfaction]] [[iso8601-durations]] [[similarity-techniques]] [[index]]
