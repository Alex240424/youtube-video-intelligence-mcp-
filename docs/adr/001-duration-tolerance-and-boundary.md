# ADR-001: Total-Duration Tolerance and Max Video Length Boundary

**Status:** Historical design proposal (reconciled with ADR-015; team ratification pending)\
**Date:** 2026-11-07\
**Deciders:** Team\
**AI assistance:** Antigravity (drafting assistance)\
**Requirements Trace:** FR-5.2, FR-5.3, D-1, OPEN-1\
**Distilled Brain Notes:** [[playlist-constraint-satisfaction]], [[playlist-duration-selection]], [[iso8601-durations]]

## Context
FR-5 requires selecting videos for a playlist under total-duration constraints and a per-video duration limit. Because video durations are discrete, exact duration matching is not always feasible without reporting shortfalls or respecting bounds.

## Decision
1. **Total Duration Tolerance:** Use a `±10%` tolerance band around target duration `T` (`[T*(1 - tau), T*(1 + tau)]` with `tau = 0.10`), evaluated in exact seconds per ADR-015. If candidate videos cannot reach the target window, report the shortfall explicitly in `constraint_report` rather than fabricating compliance.
2. **Maximum Video Length Boundary:** Treat `max_video_seconds` (and equivalent max duration constraints) as **inclusive** (`duration_seconds <= max_video_seconds`), excluding videos strictly exceeding the limit.

## Consequences
- Positive: Aligns inclusive max-duration filtering, exact-second evaluation, and `±10%` tolerance across ADR-001, ADR-008, and ADR-015.
- Negative: Shortfall cases still require user or planner revision when candidate pools cannot meet constraints.
