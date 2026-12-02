# ADR-002: Programming Language, Architecture, and Testing Stack

**Status:** Accepted\
**Date:** 2026-11-07\
**Deciders:** Team\
**AI assistance:** Antigravity (drafting assistance)\
**Requirements Trace:** D-2, OPEN-2, NFR-TST-1, TQ-1\
**Distilled Brain Notes:** [[mcp-spec-2024-11-05]], [[provider-interface]]

## Context
The project requires building a robust, high-performance MCP server that implements vector similarity, statistical analytics, constraint optimization, and JSON-RPC 2.0 communication. The runtime environment is Windows with Python 3.12, Node.js v22, and offline execution sandbox constraints.

## Decision
1. **Core Language:** **Python 3.12**.
   - Ideal for mathematical computations (TF-IDF vectorization, cosine similarity, statistical percentiles).
   - Rich standard library (`unittest`, `urllib`, `dataclasses`, `json`, `hashlib`, `re`, `math`).
2. **Data Modeling & Validation:** **Pydantic v2** (`pydantic`). Provides strict schema validation, JSON Schema export for MCP tools, and normalized immutable models.
3. **Mathematical Processing:** **NumPy** and **scikit-learn** (already available in environment) with pure Python fallback helpers ensuring zero hard binary dependencies.
4. **Test Framework:** Python's built-in `unittest` runner (`python -m unittest discover tests`). Ensures 100% offline test execution without external package installation bottlenecks.
5. **Linting & Code Quality:** Python `compileall`, typing verification (`typing`), and automated formatting inspection.

## Consequences
- Positive: Zero installation hurdles in offline/sandboxed environments; rock-solid typing and fast execution.
- Negative: Python async I/O requires careful loop handling for stdio JSON-RPC.
