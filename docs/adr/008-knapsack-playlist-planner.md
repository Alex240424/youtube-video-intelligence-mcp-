# ADR-008: Knapsack Playlist Planner via Dynamic Programming

**Status:** Accepted  
**Date:** 2026-11-20  
**Deciders:** Luminous Group & Antigravity  
**Resolves:** FR-5.2, FR-5.3  
**Affected Specs:** L4-07, ADR-001 (duration tolerance)  
**Distilled Brain Notes:** [[playlist-constraint-satisfaction]], [[iso8601-durations]]

## Context
Playlist creation must respect: target total duration (± tolerance), maximum per-video duration (inclusive boundary), and language filters. No existing greedy heuristic guarantees DP-optimal selection.

## Decision
1. **Hard filters:** Remove videos with unknown duration, duration > `max_video_seconds`, and mismatched language (or unknown language if `unknown_language_policy = "exclude"`).
2. **Deduplication:** Remove duplicates by ID, then by (channel_id, normalized_title).
3. **DP:** 10-second grid over durations. Target window: `[T*(1 − tau), T*(1 + tau)]` with `tau = 0.10`. Selection optimizes `(cumulative_relevance, −|total−T|, −|count|)`.
4. **Fallback:** If no subset fits in the window, select the closest subset and report shortfall in `constraint_report`.

## Consequences
- Deterministic, reproducible playlist output.
- Latency target `< 200ms` on candidate pool of 60 (OPEN-17 accepted).
