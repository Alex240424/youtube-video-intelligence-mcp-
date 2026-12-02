# ADR-001: Programming Language, Architecture, and Testing Stack

**Status:** Accepted\
**Date:** 2026-11-20\
**Deciders:** Project team [individual names withheld]\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** OPEN-2, CON-7\
**Affected Specs:** L0, L4\
**Distilled Brain Notes:** [[code-quality-and-linting]], [[agent-skills-format]]

## Context
The YouTube Video Intelligence MCP server requires robust typing, field-named validation errors, predictable execution, and an isolated offline testing capability. We must formalize the programming runtime, schema validation tool, testing framework, and static analysis tooling.

## Decision
1. **Runtime:** Python 3.12 LTS.
2. **Protocol & Server:** Model Context Protocol (MCP) JSON-RPC 2.0 interface.
3. **Data Modeling & Validation:** Pydantic v2 with frozen models for domain immutability and precise field-named validation errors (FR-0.1).
4. **Pure Core:** Zero I/O, zero network, zero provider imports in `core/` (NFR-TST-2).
5. **Testing & Quality:** Standard library `unittest` + `pytest` (with sockets disabled in CI), `ruff` for linting, and `mypy` strict on `core/`.
6. **Persistence:** Built-in SQLite and in-memory caches. No heavy external database or ML framework required.

## Consequences
- Fast execution, zero native build overhead.
- Deterministic, unit-testable scoring and planning algorithms.
