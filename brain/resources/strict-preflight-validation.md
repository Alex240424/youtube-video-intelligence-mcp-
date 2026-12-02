---
title: strict-preflight-validation
date: 2026-11-27
authors: [AI assistant]
tags: [technical-research, phase5]
---

# Preflight input validation

**Requirement trace:** FR-0.1, NFR-SEC-3, TQ-4, TQ-8  
**Sources:** src/yt_mcp/tools/registry.py; src/yt_mcp/tools/definitions.py; src/yt_mcp/core/identifiers.py; tests/test_phase4_compliance.py  
**Review:** AI-authored; team review and issue/PR references pending.

## Summary
Validate parameter shape, nested period keys, IDs, language tags, numeric bounds and proposal fields before provider calls. Invalid input reports the offending field. Syntactic validity is not proof of existence; the provider resolves valid references. Periods require start and end, with exclusive end.

## Verification and limitations
Phase 4 regression tests cover malformed candidate IDs, period objects and language, with no provider work on validation failure. User Windows suite: 212 collected, 211 passed, 1 POSIX-only skip.

## Related knowledge
[[security-and-compliance]] [[index]]
