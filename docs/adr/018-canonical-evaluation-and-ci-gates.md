# ADR-018: Evaluation and CI gates

**Status:** Proposed ratification of observed v1.3.1 behavior (27 November 2026); reconciled in Stage 2 Task 2d. AI-assisted draft; formal team ratification pending.

**Requirements:** NFR-PERF, NFR-ACC, TR-5–TR-7, PR-9/10; OPEN-10, OPEN-12.

**Context:** Earlier quality and testing records (`ADR-010` and `ADR-012`) contain overlapping or differing figures for test coverage thresholds, live testing cadence, and quota budgets. This record separates historical proposals, reference/codebase behavior descriptions, and unresolved team decisions.

## Decision
1. **Coverage Thresholds (Historical vs. Ratification):** Historical `ADR-010` cites an `>= 85%` target across core business modules, whereas `ADR-012` lists `>= 80%` in its CI table. Treat both as historical/proposed targets subject to team agreement and test-suite integration rather than already-verified runtime metrics.
2. **Live Testing Cadence & Quota Budgets:** Historical `ADR-010` references a daily live testing cap of `250` quota units/day, while `ADR-012` references a weekly live workflow (`live-api.yml`) capped at `500` quota units, and `ADR-018` notes a one-pair live pilot / cold-warm benchmark structure. Treat these as distinct historical/proposed budget specifications requiring team reconciliation; PR CI runs offline with `0` live quota units.
3. **CI & Local Gates:** Run offline validation gates (`validate_skills.py`, `validate_brain.py`, secret scanning, and test/lint/type checks as integrated in the repository) without requiring live YouTube credentials or mutating external state.
4. **Distinction of Evidence:** Clearly separate historical ADR proposals, observed reference/codebase behavior descriptions, and unresolved team decisions or unexecuted remote/runtime runs.

## Consequences and review
- **Reconciled in Task 2d:** Discrepancies between `80%` and `85%` coverage and between `250/day` and `500/week` live quota caps are explicitly documented as unresolved/historical differences rather than silently merged as settled facts.
- **Pending / Unresolved:** Team ratification of final coverage/quota thresholds, integration of full test suites, and execution/review of remote CI and live evaluation runs remain open.

**Brain Citations:** [[local-check]], [[quota-costs]], [[second-brain-workflow]].
