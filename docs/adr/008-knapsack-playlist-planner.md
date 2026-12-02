# ADR-008: Knapsack Playlist Planner via Dynamic Programming

**Status:** Historical design proposal (reconciled with ADR-001 and ADR-015; team ratification pending)\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** FR-5.2, FR-5.3\
**Affected Specs:** L4-07, ADR-001, ADR-015\
**Distilled Brain Notes:** [[playlist-duration-selection]], [[playlist-constraint-satisfaction]], [[iso8601-durations]]

## Context
Playlist planning must select videos within target duration bounds, enforce inclusive per-video duration limits, and apply language/metadata filters deterministically.

## Decision
1. **Hard filters & inclusive boundary:** Exclude videos with missing duration, duration strictly greater than `max_video_seconds` (inclusive boundary: `duration_seconds <= max_video_seconds`), or disallowed language per `unknown_language_policy`.
2. **Deduplication:** Deduplicate by video ID and/or `(channel_id, normalized_title)` as specified in planner rules.
3. **Exact-second / bounded selection & tolerance:** Evaluate durations in exact seconds (`duration_seconds`) with `±10%` total-duration tolerance (`[T*(1 - tau), T*(1 + tau)]`, `tau = 0.10`), reconciling historical 10-second grid notes against ADR-015's exact-seconds specification.
4. **Shortfall handling:** When candidate durations cannot satisfy the target window, return the best available selection with an explicit shortfall report rather than silently fabricating duration compliance.

## Consequences
- Positive: Aligns duration boundary and tolerance semantics across ADR-001, ADR-008, and ADR-015.
- Negative: Grid granularity vs. exact-second DP performance remains subject to implementation and benchmark verification in Stage 3.
