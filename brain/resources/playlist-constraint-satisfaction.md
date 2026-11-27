---
title: playlist-constraint-satisfaction
tags: [historical]
record_status: historical-metadata-incomplete
---
# Playlist Constraint Satisfaction & Knapsack Selection

> **Current-version clarification (2026-11-27):** The greedy algorithm below is historical design background. Current selection is exact-second dynamic programming; see [[playlist-duration-selection]].

**Requirement Trace:** FR-5.1..6, OPEN-1, ADR-001  
**Related Notes:** [[similarity-techniques]], [[iso8601-durations]]

## Problem
Given a pool of candidate videos $C$, a requested total duration $T_{\text{target}}$ (e.g. 120 minutes = 7200s), a per-video maximum length $L_{\text{max}}$ (e.g. 20 minutes = 1200s), and a language filter $Lang$:
Select an ordered subset $S \subseteq C$ such that:
1. **Per-Video Constraint:** $\forall v \in S, \quad \text{duration}(v) \le L_{\text{max}}$.
2. **Language Constraint:** $\forall v \in S, \quad \text{language}(v) = Lang$ (or flagged unknown if allowed).
3. **Total Duration Constraint:**
   $$| \sum_{v \in S} \text{duration}(v) - T_{\text{target}} | \le \text{Tolerance}$$
   Or cumulative duration approaches $T_{\text{target}}$ without exceeding $T_{\text{target}} \times (1 + \text{tolerance})$.
4. **Relevance Maximization:**
   $$\max \sum_{v \in S} \text{Score}_{\text{relevance}}(v)$$

## Algorithmic Approach
1. **Hard Filtering:**
   - Drop all $v$ where $\text{duration}(v) > L_{\text{max}}$.
   - Drop all $v$ with incompatible language.
   - Deduplicate candidates by `video_id`.
2. **Relevance Ranking:**
   - Sort filtered candidates by topic relevance score descending.
3. **Greedy Knapsack Selection with Tolerance:**
   - Accumulate highest-scoring candidates while cumulative duration does not exceed $T_{\text{target}} + \text{tolerance\_seconds}$.
   - If candidate exceeds upper bound, skip and attempt smaller candidates.
4. **Shortfall Detection:**
   - If available candidates total less than $T_{\text{target}} - \text{tolerance\_seconds}$, report shortfall explicitly in `constraint_report` rather than silently relaxing constraints.

- Current related note: [[playlist-duration-selection]].
