# ADR-001: Total-Duration Tolerance and Max Video Length Boundary

**Status:** Accepted  
**Date:** 2026-11-07  
**Deciders:** Team & Antigravity  
**Requirements Trace:** FR-5.2, FR-5.3, D-1, OPEN-1  
**Distilled Brain Notes:** [[playlist-constraint-satisfaction]], [[iso8601-durations]]

## Context
FR-5 requires creating a playlist based on constraints including a target total duration and a maximum per-video duration. YouTube video durations are discrete values, so an exact match to a target (e.g. exactly 120 minutes) is often mathematically impossible without cutting videos. We must specify:
1. What tolerance is accepted for total playlist runtime.
2. Whether the `max_video_minutes` constraint is inclusive ($\le$) or exclusive ($<$).

## Decision
1. **Total Duration Tolerance:**
   - The total duration target shall have a configurable tolerance of **$\pm 10\%$** (e.g. for a 120-minute target, an acceptable range is 108 to 132 minutes).
   - The selection algorithm prioritizes reaching the target closely without exceeding the upper bound whenever possible. If candidate inventory is insufficient to reach the lower bound, the proposal is generated with an explicit shortfall notice in `constraint_report` rather than relaxing constraints.
2. **Maximum Video Length Boundary:**
   - The boundary is **inclusive**: a video of duration exactly equal to `max_video_minutes` is allowed ($\text{duration} \le \text{max\_video\_minutes}$).
   - Any video strictly greater than `max_video_minutes` is eliminated during the hard-filtering phase.

## Consequences
- Positive: Predictable, deterministic playlist assembly; transparent reporting of shortfalls.
- Negative: If candidate pool is small or poorly matched, some targets may trigger shortfall notices.
