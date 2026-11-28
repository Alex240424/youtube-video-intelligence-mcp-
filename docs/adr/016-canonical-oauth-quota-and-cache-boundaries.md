# ADR-016: Canonical OAuth, Quota and Cache Boundaries

**Status:** Proposed
**Date:** 2026-11-28
**Deciders:** Pending team review
**Related Decision Files:** `003-quota-cost-table.md` (quota), `004-oauth-scope-selection.md` (OAuth), `006-quota-cost-table.md` (application credits), `007-cache-storage-and-ttl.md` (cache), `009-cache-architecture-and-ttls.md` (cache), `010-provider-protocol-and-recorded-provider.md` (provider).

**Numbering note:** `003-mcp-transport-and-oauth.md` is a separate transport decision that also uses ADR-003. References in this document identify decisions by filename to avoid ambiguity.
**Distilled Brain Notes:** [[oauth-scopes]], [[oauth-refresh-and-local-state]], [[quota-costs]], [[quota-ledger-and-cache]]

## Context

The provider, OAuth, quota, and cache decisions are documented across
multiple ADRs and research notes. Some historical proposals contain
conflicting values or describe implementation details that cannot be
verified from the current repository checkout.

This ADR brings the relevant boundaries together for team review.
It does not claim that the proposed runtime behaviour has been
implemented.

## Decision Proposal

### 1. Provider Boundary

The provider abstraction should isolate YouTube Data API access from
the MCP-facing application logic.

Provider protocol and testing decisions are documented separately
in ADR-010. The current checkout does not contain the reference
provider runtime implementation, so its operational behaviour
cannot be verified here.

### 2. OAuth Scope Boundary

The historical OAuth design distinguishes read and write access:

| Use case | Scope documented in research |
|---|---|
| Authorized read operations | `https://www.googleapis.com/auth/youtube.readonly` |
| Historical playlist write operations | `https://www.googleapis.com/auth/youtube` |

Google documentation lists multiple accepted scopes for
`playlists.insert`, including `youtube`, `youtube.force-ssl`, and
`youtubepartner`. This ADR does not claim that `youtube.force-ssl`
is the narrowest available scope.

Write authorization should be requested only when a user-confirmed
operation requires it.

OAuth token storage, refresh behaviour, and exact runtime scope
selection remain unverified because the corresponding implementation
is not present in the current checkout.

A refresh-token expiry condition associated with an external OAuth
application in Testing status must not be generalized to every OAuth
application or token.

### 3. Google API Quota and Application Credits

Two separate accounting concepts must be maintained:

**Google API quota**

| API method category | Documented Google quota cost |
|---|---:|
| Common list methods, such as `videos.list` and `channels.list` | 1 unit |
| Playlist insert methods, including `playlists.insert` | 50 units |
| `search.list` | 1 unit per call; separate bucket |
| `videos.insert` | 1 unit per call; separate bucket |

Google documents three default daily quota buckets:

- `search.list`: 100 calls per day, at 1 unit per call.
- `videos.insert`: 100 calls per day, at 1 unit per call.
- All other endpoints combined: 10,000 units per day.

These are separate quota allocations. The two method-specific buckets
must not be treated as part of the shared 10,000-unit bucket. Default
allocations are subject to change.

**Historical application-level credits**

| Operation category | Historical local credits |
|---|---:|
| List operations | 1 |
| Search operations | 100 |
| Insert operations | 50 |

The historical local application budget was 10,000 credits per day.
It is not Google's daily quota allocation and must not be presented
as remaining Google API quota.

The current runtime configuration, pre-call verification, and
persistent accounting implementation are unverified.

### 4. Cache Boundary

The historical cache ADRs contain conflicting proposals:

| Data category | ADR-007 | ADR-009 |
|---|---:|---:|
| Public metadata | 1 hour | 24 hours |
| Search results | 30 minutes | 6 hours |
| Private data | 5 minutes | 15 minutes |

ADR-007 describes an in-memory, thread-safe LRU cache.
ADR-009 discusses in-memory or SQLite storage and SHA-256-based keys.

Neither proposal can be confirmed as the current runtime design
from the available checkout.

The canonical storage backend, TTL values, invalidation rules,
and treatment of private data require explicit team review.
No single set of historical TTLs is ratified by this proposal.

### 5. Evidence and Verification Boundary

The current repository checkout contains no reference provider,
OAuth, quota, or cache runtime implementation to verify these
historical claims against.

The following remain unverified:

- Provider implementation and API-call behaviour.
- OAuth flow, scope selection, token storage, and refresh handling.
- Local quota configuration, enforcement, and persistence.
- Cache backend, TTL configuration, invalidation, and privacy handling.
- Runtime tests and offline CI behaviour for these components.

Research notes and historical ADRs provide design evidence, not
proof of current runtime implementation.

## Consequences

- Google API quota costs remain distinct from local application credits.
- OAuth read and write permissions remain explicitly differentiated.
- Historical cache proposals remain traceable without silently
  selecting one as the canonical runtime policy.
- Runtime claims require source-code and test evidence.
- This ADR remains Proposed until the team reviews the unresolved
  decisions and explicitly approves a canonical design.

## References

- [[oauth-scopes]]
- [[oauth-refresh-and-local-state]]
- [[quota-costs]]
- [[quota-ledger-and-cache]]
- [[provider-interface]]
- [[srs]]
- [YouTube Data API Quota Costs](https://developers.google.com/youtube/v3/determine_quota_cost)
- [YouTube Data API Authorization](https://developers.google.com/youtube/v3/guides/authentication)
