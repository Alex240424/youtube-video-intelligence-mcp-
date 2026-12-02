# ADR-012: Quality Gates, Coverage Thresholds, and CI Workflow

**Status:** Historical design proposal (reconciled with ADR-010 and ADR-018 in Task 2d; team ratification pending)\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** OPEN-14, CON-7, NFR-TST-1 to NFR-TST-4\
**Affected Specs:** L8\
**Distilled Brain Notes:** [[local-check]], [[second-brain-workflow]]

## Context
Automated checks are intended to catch regressions on PRs while keeping default PR runs offline. Reconcile alongside ADR-010 and ADR-018.

## Decision

| Gate | Tool / Check | Notes / Status |
|---|---|---|
| Lint / Type / Unit / Coverage | `ruff`, `mypy`, `pytest`, `coverage.py` | `>= 80%` listed here vs. `>= 85%` in ADR-010; subject to team agreement & test suite |
| Secret scan | Secret scanner | `0` violations required |
| Skill validation | `scripts/validate_skills.py` | `0` errors required |
| Brain validation | `scripts/validate_brain.py` | `0` broken links required |
| Local check | `local_check.py` | Offline local health check when present |

**Live API tests:** Separate from offline PR CI (`0` live quota on PRs); weekly schedule (`500` units in this draft vs. `250/day` in ADR-010 and one-pair live pilot in ADR-018) remains subject to team ratification.

## Consequences
- Positive: Keeps PR checks offline-first and surfaces coverage/quota discrepancies explicitly.
- Negative: Final thresholds and remote CI runs remain pending team ratification and Stage 3 execution.
