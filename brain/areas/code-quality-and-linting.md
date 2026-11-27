---
title: code-quality-and-linting
tags: [historical]
record_status: historical-metadata-incomplete
---
# Code Quality and Linting Standards

**Area Owner:** Team  
**Related Notes:** [[local-check]], [[provider-interface]]

## Standards
- Python 3.12 syntax with strict type annotations (`typing`).
- Pure functions separated from side effects (injected clocks, ledgers, caches).
- Zero circular imports; interface layer depends on services; services depend on `VideoDataProvider` interface; providers never leak raw API JSON.
- Code style verified via compileall and linters.
