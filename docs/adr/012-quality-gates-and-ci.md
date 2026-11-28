# ADR-012: Quality Gates, Coverage Thresholds, and CI Workflow

**Status:** Accepted  
**Date:** 2026-11-20  
**Deciders:** Luminous Group & Antigravity  
**Resolves:** OPEN-14, CON-7, NFR-TST-1 to NFR-TST-4  
**Affected Specs:** L8  
**Distilled Brain Notes:** [[local-check]], [[code-quality-and-linting]]

## Context
The project must have automated gates to prevent regressions on each PR. We must specify coverage targets, linting rules, secret scanning, and import-layer enforcement.

## Decision

| Gate | Tool | Threshold |
|---|---|---|
| Lint | ruff | 0 warnings in `src/yt_mcp/` |
| Type check | mypy (strict) | 0 errors in `yt_mcp/core/` |
| Import boundary | AST linter (test_yt_mcp_core_pure.py) | `core/` has zero forbidden imports |
| Unit tests | pytest offline | 0 failures |
| Coverage | coverage.py | ≥ 80% |
| Secret scan | custom scanner | 0 violations |
| Skill validation | validate_skills.py | 0 errors |
| Brain validation | validate_brain.py | 0 broken links |
| Local check | local_check.py | 5/5 PASS |

**Live API tests** run weekly in a separate workflow (`live-api.yml`) capped at 500 units.

## Consequences
- Zero-tolerance for secret leaks and broken wikilinks in CI.
- Offline-first development allows contributions without Google API access.
