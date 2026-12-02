---
title: playlist-duration-selection
date: 2026-11-27
authors: [AI assistant]
tags: [technical-research, phase5]
---

# Exact-second constrained playlist selection

**Requirement trace:** FR-5.1..5.6, SK-1.3, NFR-ACC  
**Sources:** src/yt_mcp/core/planner.py (select_playlist); src/yt_mcp/services/planner.py; config.toml [planner]; docs/v1_2_release_report.md  
**Review:** AI-authored; team review and issue/PR references pending.

## Summary
Selection uses a bounded exact-second dynamic program, not the historical greedy approach. It filters by minimum and maximum duration, language and topic coverage, then chooses a feasible subset near the target; default tolerance is 10%. Required unmet constraints block creation. Metadata cannot certify spoken language or curriculum quality.

## Verification and limitations
Recorded demo: 1750 seconds for a 1800-second target with two eligible fixture videos. Actual planning quality depends on the candidate pool.

## Related knowledge
[[playlist-constraint-satisfaction]] [[index]]
