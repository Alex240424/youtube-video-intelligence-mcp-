---
title: playlist-duration-selection
date: 2026-11-27
authors: [ChatGPT, Anish Nagubandi]
tags: [playlist, algorithms, duration-selection, phase5]
---

# Playlist Duration Selection

**Requirement Trace:** FR-5.1..5.6, SK-1.3, NFR-ACC, OPEN-1, ADR-001 (pending verification)
**Sources:** `brain/resources/playlist-constraint-satisfaction.md`, `config.toml` (`[planner]`), `docs/v1_2_release_report.md`
**Evidence Status:** PENDING VERIFICATION — `ADR-001` location and exact-second dynamic programming implementation/tests have not yet been verified in the active repository.

## Purpose

Document the bounded exact-second playlist duration-selection design claim and keep its verification status explicitly pending until confirmed in code and tests.

## Current Design Claim (Pending Verification)

* Reference and research notes describe a **bounded exact-second dynamic program** rather than the historical greedy knapsack approach documented in `playlist-constraint-satisfaction.md`.
* **Status is pending:** Do not treat exact-second dynamic programming or `ADR-001` as verified until implementation code and tests are located and checked in the active repository.
* Candidate filtering is documented to check per-video duration bounds, language policy, and topic coverage, selecting a subset near the target duration (10% default tolerance in notes) without silently relaxing required constraints.

## Selection Constraints

1. **Per-video duration:** Each selected video must respect the configured minimum and maximum video length.
2. **Language:** Selected videos must satisfy the requested language policy. Unknown languages are allowed only when explicitly configured.
3. **Total duration:** Selection must respect the requested total duration and its permitted tolerance.
4. **Relevance & topic coverage:** Candidate relevance and topic coverage are considered when selecting videos.
5. **Deduplication:** Candidate videos must not be selected more than once.

## Verification Status & Limitations

* **Pending implementation and test verification:** `ADR-001`, dynamic programming implementation details, and regression tests remain **pending** verification.
* **Metadata limitations:** YouTube metadata cannot certify spoken language accuracy or curriculum quality; actual planning quality depends on the candidate pool.

## Next Verification Actions

1. Locate `ADR-001` and inspect the active planner implementation and configuration.
2. Verify unit/integration tests covering duration bounds, language restrictions, and infeasible selections.
3. Update this note once implementation and tests are verified.

## Related Notes

[[playlist-constraint-satisfaction]] [[iso8601-durations]] [[similarity-techniques]] [[index]]
