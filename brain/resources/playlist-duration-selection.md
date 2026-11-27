---
title: playlist-duration-selection
date: 2026-11-27
authors: [ChatGPT]
tags: [playlist, algorithms, duration-selection]
---

# Playlist Duration Selection

**Requirement Trace:** FR-5.1..6, OPEN-1, ADR-001 (referenced but not located)  
**Source:** `brain/resources/playlist-constraint-satisfaction.md`  
**Evidence Status:** Current-version design claim; ADR and implementation verification pending.

## Purpose

Document the current playlist duration-selection approach referenced by the project research notes.

## Current Design Claim

The current-version clarification in `playlist-constraint-satisfaction.md` states that playlist selection uses exact-second dynamic programming.

The historical greedy knapsack algorithm in that note is not identified as the current selection algorithm.

## Selection Constraints

The historical constraint description identifies the following selection requirements:

1. **Per-video duration:** Each selected video must respect the configured maximum video length.
2. **Language:** Selected videos must satisfy the requested language policy. Unknown languages may be allowed only when explicitly configured.
3. **Total duration:** Selection must consider the requested total duration and its permitted tolerance.
4. **Relevance:** Candidate relevance is considered when selecting videos.
5. **Deduplication:** Candidate videos should not be selected more than once.

These constraints are documented in the historical research note. Their current implementation must be verified separately.

## Algorithm Verification Status

The repository search did not locate:
- ADR-001 containing the algorithm decision.
- Source code demonstrating exact-second dynamic programming.
- Tests verifying the claimed algorithm.

Consequently, the following details remain unverified:

- Dynamic programming state representation.
- Optimization objective and tie-breaking rules.
- Tolerance handling.
- Complexity and performance characteristics.
- Behavior when no feasible selection exists.

Do not claim that exact-second dynamic programming is implemented or tested until supporting code and test evidence are available.

## Related Notes

[[playlist-constraint-satisfaction]] [[iso8601-durations]] [[similarity-techniques]]

## Next Verification Actions

1. Locate or recover ADR-001.
2. Identify the playlist selection implementation.
3. Add tests for exact duration, maximum video length, language restrictions and infeasible selections.
4. Update this note with verified implementation and test references.
