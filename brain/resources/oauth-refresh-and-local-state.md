---
title: oauth-refresh-and-local-state
date: 2026-11-27
authors: [AI assistant]
tags: [technical-research, phase5]
---

# OAuth refresh and local account boundary

**Requirement trace:** CON-4, NFR-SEC-1, NFR-SEC-2, FR-3, FR-4, FR-5  
**Sources:** src/yt_mcp/auth/scope_manager.py; src/yt_mcp/auth/refresh.py; src/yt_mcp/auth/token_store.py; src/yt_mcp/auth/cli.py; docs/v1_3_1_phase4_report.md  
**Review:** AI-authored; team review and issue/PR references pending.

## Summary
Read scope is youtube.readonly; write authorization uses youtube.force-ssl. The local authorization CLI grants scope outside the client. Refresh uses a fixed Google HTTPS endpoint, checks the active authorization and persists a renewed record without reporting token contents. The status command is read-only. Local token state is outside the repository.

## Verification and limitations
User-reported v1.3 Windows/Claude expired-to-valid transition succeeded. Google Testing-mode refresh credentials can expire; reauthorize locally if needed. v1.3.1 Windows ACL screening found no unexpected allow entries but cannot prove effective access or encryption.

## Related knowledge
[[oauth-scopes]] [[index]]
