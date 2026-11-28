# ADR-018: Evaluation and CI gates

**Status:** Proposed ratification of observed v1.3.1 behavior (27 November 2026); reconciled in Stage 2 Task 2d. AI-assisted draft; formal team ratification pending.

**Requirements:** NFR-PERF, NFR-ACC, TR-5–TR-7, PR-9/10; OPEN-10, OPEN-12.

**Context:** Earlier quality records (`ADR-010` and `ADR-012`) list differing coverage thresholds (`85%` vs. `80%`) and live quota schedules (`250` units/day vs. `500` units/week), while observed `v1.3.1` reference behavior defines specific offline/live evaluation benchmarks and metrics. This record reconciles those specifications and separates historical proposals, reference implementation behavior descriptions, and unresolved team decisions.

## Decision
1. **Evaluation Policy (Observed Reference Behavior — Ratification Pending):**
   - **Cold/Warm Paired Benchmark:** Measure cold vs. warm cache latency and quota savings using paired runs over recorded fixtures (`RecordedProvider`) without live API calls.
   - **One-Pair Live Pilot:** Bound live evaluation runs to a minimal one-pair live pilot using read-only/key-only public metadata requests, isolated from default PR CI.
   - **Retrieval Quality Metrics:** Evaluate recommendation/similarity ranking using fixed-slot `P@K` and returned-item precision against documented relevance criteria, with team agreement on target values and relevance labels still pending.
   - **Fixture vs. Live Isolation & Concurrency:** Keep recorded fixtures strictly separated from live API runs, and test concurrency/locking behavior using deterministic mock concurrency rather than live quota burn.
2. **Quota Accounting Boundary (per ADR-016):**
   - Local application credits and local ledger/budget tracking are distinct from Google's official YouTube Data API v3 quota units, as documented in `ADR-016` and `[[quota-costs]]`. Do not treat local budget or application credit consumption as actual Google API quota consumption.
3. **Reconciliation of Historical Coverage & Quota Budgets:**
   - **Coverage Thresholds:** Historical `ADR-010` proposes `>= 85%` coverage across core business modules, whereas `ADR-012` lists `>= 80%` in its CI gate table. Both remain historical/proposed targets pending team ratification and Stage 3 test-suite integration.
   - **Live Testing Cadence & Budgets:** Historical `ADR-010` proposes a daily live testing cap of `250` quota units/day; `ADR-012` proposes a weekly workflow (`live-api.yml`) capped at `500` quota units; and the `v1.3.1` evaluation policy specifies a bounded one-pair live pilot. Default PR CI runs 100% offline with `0` live quota units.
4. **Offline CI & Local Validation Gates:**
   - Run offline gates (`scripts/validate_skills.py`, `scripts/validate_brain.py`, secret scanning, plus lint/type/unit/coverage and `local_check.py` as integrated in Stage 3) without live credentials or external writes.

## Consequences and review
- **Reconciled in Task 2d:** Explicitly documents the evaluation policy (cold/warm paired benchmark, one-pair live pilot, fixed-slot `P@K` and returned precision, fixture/live separation, mock concurrency), separates local application credits from official Google API quota units per `ADR-016`, and records the unresolved `80%`/`85%` coverage and `250/day` vs. `500/week` quota budget differences.
- **Pending / Unresolved:** Team ratification of target metrics, labels, coverage percentage, and live quota caps, plus Stage 3 code/test integration and remote CI execution, remain open.

**Brain Citations:** [[local-check]], [[quota-costs]], [[second-brain-workflow]].
