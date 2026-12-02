# ADR-010: Quality Gates, Coverage Thresholds, and Quota Budgets

**Status:** Historical design proposal (reconciled with ADR-012 and ADR-018 in Task 2d; team ratification pending)\
**Date:** 2026-11-07\
**Deciders:** Team\
**AI assistance:** Antigravity (drafting assistance)\
**Requirements Trace:** D-10, OPEN-10, TQ-5, TQ-6, NFR-QUO-5\
**Distilled Brain Notes:** [[local-check]], [[quota-costs]]

## Context
Historical quality and quota budget targets were drafted for CI, local checks, and live testing. See ADR-012 and ADR-018 for reconciled CI and evaluation records.

## Decision
1. **Test Coverage Target (Proposed):** Historical proposal notes `>= 85%` across core business modules (`ADR-012` notes `>= 80%`; final threshold and test-suite verification remain pending team agreement and Stage 3 test integration).
2. **PR CI Execution Budget:** `0` live quota units; pull request checks run offline without live credentials.
3. **Live Testing Budget (Proposed):** Historical proposal cites up to `250` quota units/day (`ADR-012` notes a weekly workflow capped at `500` units; ADR-018 notes a one-pair live pilot and unresolved team decisions).
4. **Latency Targets (Proposed):** Historical targets for core logic and local dispatch overhead remain subject to benchmark verification.

## Consequences
- Positive: Documents historical budget and coverage proposals without overstating unverified runtime metrics.
- Negative: Discrepancies with ADR-012 and ADR-018 require team ratification and Stage 3 test/benchmark execution.
