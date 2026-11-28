# ADR-010: Quality Gates, Coverage Thresholds, and Quota Budgets

**Status:** Accepted  
**Date:** 2026-11-07  
**Deciders:** Team & Antigravity  
**Requirements Trace:** D-10, OPEN-10, TQ-5, TQ-6, NFR-QUO-5  
**Distilled Brain Notes:** [[local-check]], [[quota-costs]]

## Context
Clear quantitative gates are needed for continuous integration (CI), local development checks, test coverage, and live testing quota budgets.

## Decision
1. **Test Coverage Threshold:**
   - Minimum unit and integration test coverage: **$\ge 85\%$** across core business modules (`similarity`, `playlist_planner`, `engagement`, `duration`, `validator`, `quota_guard`).
2. **PR CI Execution Budget:**
   - **0 live quota units**. PR CI operates 100% offline using `RecordedProvider` and `FakeProvider`. No live credentials configured in pull request runs.
3. **Scheduled Live Testing Budget:**
   - Daily automated live workflow is capped at a strict budget of **250 quota units / day** (2.5% of total 10,000 allowance). If budget limit is reached, workflow terminates safely.
4. **Performance Targets:**
   - Core computational logic (similarity matrix, knapsack solver, engagement aggregation) execution latency: **$< 100\text{ms}$** for pools up to 100 videos.
   - Local MCP tool dispatch overhead: **$< 20\text{ms}$**.

## Consequences
- Positive: High confidence in code reliability without risking project quota exhaustion.
- Negative: Requires maintaining sanitised fixture files for offline integration suites.
