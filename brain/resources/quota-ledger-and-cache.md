---
title: quota-ledger-and-cache
date: 2026-11-27
authors: [AI assistant]
tags: [technical-research, phase5]
---

# Persistent quota and cache boundaries

**Requirement trace:** FR-0.3, NFR-QUO, CON-3, TQ-6  
**Sources:** config.toml [quota], [cache]; src/yt_mcp/services/persistent_quota.py; src/yt_mcp/providers/cache.py; docs/v1_3_1_phase4_report.md  
**Review:** AI-authored; team review and issue/PR references pending.

## Summary
The application uses weighted local credits (list 1, search 100, insert 50; daily budget 10000; America/Los_Angeles reset). This is not Google billing or remaining cloud quota. Persistent per-attempt accounting includes old unclassified entries, excludes external usage, and protects the current day. Cache hits are process-local; live playlist entries and OAuth-only metadata are not retained across tool calls.

## Verification and limitations
Public metadata TTL 86400 seconds and search TTL 21600 seconds are defaults. Performance/cache effects still require measured evaluation. Recorded-mode usage is simulated, not live charges.

## Related knowledge
[[quota-costs]] [[index]]
