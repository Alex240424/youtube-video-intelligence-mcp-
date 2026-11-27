---
title: quota-costs
tags: [historical]
record_status: historical-metadata-incomplete
---
# YouTube Data API v3 Quota Costs and Governance

> **Current-version clarification (2026-11-27):** Current operational policy: [[quota-ledger-and-cache]]. Historical quota descriptions below are not an authoritative live cloud quota figure.

**Requirement Trace:** CON-3, FR-0.3, NFR-QUO-1..5, TQ-6  
**Related Notes:** [[provider-interface]]

## Current reference (26 November 2026)
Google documents a separate default 100-search-call daily allocation and a combined 10,000-unit allocation for other endpoints: https://developers.google.com/youtube/data/determine_quota_cost. The application retains the conservative historical weights below as local credits, not exact Google billing. Existing unclassified ledger entries are not retrospectively assigned to either bucket. External usage is excluded; cache hits are process-local.

## Historical quota policy
- Google Cloud projects receive a default allocation of **10,000 units / day**.
- Quota is a shared resource; exceeding it produces `quotaExceeded` HTTP 403 errors until Pacific Standard Time midnight reset.

## Conservative application weight table
These weights are deliberately retained for the local budget:

| API Resource & Method | HTTP Verb | Quota Cost (Units) | Usage in Project |
|---|---|---|---|
| `videos.list` | GET | 1 | Seed metadata, candidate enrichment |
| `channels.list` | GET | 1 | Channel profiles, seed details |
| `playlists.list` | GET | 1 | Channel playlist discovery, user playlists |
| `playlistItems.list`| GET | 1 | Channel upload items, playlist contents |
| `subscriptions.list`| GET | 1 | User subscriptions |
| `search.list` | GET | 100 | Candidate discovery by keyword/topic |
| `playlists.insert` | POST | 50 | Creation of new playlist |
| `playlistItems.insert`| POST | 50 | Addition of each video to playlist |

## Quota Guard Architecture
1. **Call Planning:** Before any provider call, services compute estimated units:
   $$\text{Estimated} = N_{\text{search}} \times 100 + N_{\text{read}} \times 1 + N_{\text{write\_pl}} \times 50 + N_{\text{write\_item}} \times 50$$
2. **Pre-Call Verification:** If $\text{Estimated} > \text{Budget}_{\text{remaining}}$, the workflow terminates immediately with `QUOTA_BUDGET_EXCEEDED` and zero provider calls are made.
3. **Cache Policy:** Cache hits consume **0 quota units**.
4. **Ledgering:** Every real API call increments `spent_units` in a persistent or in-memory ledger.

- Current related note: [[quota-ledger-and-cache]].
