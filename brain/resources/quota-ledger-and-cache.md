---
title: quota-ledger-and-cache
date: 2026-11-27
authors: [ChatGPT]
tags: [technical-research, phase5]
---
# Persistent Quota Ledger and Cache Boundaries

> **Review update (2026-11-28):** This note records historical quota-ledger and cache design information. The current repository does not contain the referenced implementation files, so implementation behaviour and configuration values remain unverified.

**Requirement trace:** FR-0.3, NFR-QUO, CON-3, TQ-6

**Historical source references:** `config.toml` (`quota`, `cache`), `src/yt_mcp/services/persistent_quota.py`, `src/yt_mcp/providers/cache.py`, and `docs/v1_3_1_phase4_report.md`. These files are not present in the current checkout.

## 1. Historical Application Credit Weights

The earlier design records the following local application credit weights:

| Operation | Historical Local Credits |
|---|---:|
| List | 1 |
| Search | 100 |
| Insert | 50 |

These are internal application weights, not Google's actual YouTube Data API quota costs. Refer to [[quota-costs]] for the distinction and documented Google API costs.

The historical daily application budget was 10,000 credits. Its current configuration and enforcement are unverified.

## 2. Historical Quota Ledger Design

Earlier documentation described persistent per-attempt quota accounting, treatment of older unclassified entries, exclusion of external API usage, and protection of current-day accounting.

These behaviours are retained as historical design claims only. The implementation and its edge cases cannot be verified from the current repository.

## 3. Historical Cache Design

Earlier documentation recorded these cache TTL values:

| Cache Category | Historical TTL |
|---|---:|
| Public metadata | 86,400 seconds |
| Search results | 21,600 seconds |

The earlier note also described process-local cache hits and limitations on retaining live playlist entries and OAuth-only metadata across tool calls.

These values and behaviours are not confirmed as current implementation defaults.

## 4. Verification Status

The current checkout does not contain the referenced quota configuration, persistent ledger implementation, cache implementation, or phase report.

Therefore, the following remain unverified:

- Persistent quota accounting and ledger recovery.
- Handling of old or unclassified ledger entries.
- Daily budget enforcement and reset behaviour.
- Cache storage scope and persistence.
- Cache invalidation and TTL enforcement.
- Whether cache hits avoid provider calls.
- Recorded-mode quota accounting.
- Measured performance improvements.

Implementation claims should be updated only after the relevant source code and tests are available for inspection.

## Related Knowledge

[[quota-costs]]
[[oauth-refresh-and-local-state]]
[[quota-and-performance-governance]]
[[index]]
