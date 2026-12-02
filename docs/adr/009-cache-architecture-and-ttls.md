# ADR-009: Cache Architecture and TTLs

**Status:** Accepted\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**Distilled Brain Notes:** [[quota-ledger-and-cache]]

## Context

The project requires a caching strategy to reduce repeated YouTube Data
API requests, improve response times, and limit unnecessary quota use.

A historical cache proposal describes different TTL values for public
metadata, private data, and search results. It also discusses possible
in-memory and SQLite storage.

## Decision

Retain the following values as a historical cache proposal:

| Data category | Historical TTL |
|---|---:|
| Public metadata | 24 hours |
| Private data | 15 minutes |
| Search results | 6 hours |

The historical proposal considered in-memory and SQLite storage.
It also described using SHA-256-based cache keys.

These details are retained for traceability. They are not verified
defaults or confirmed implementation characteristics of the current
runtime.

## Cache Design Considerations

- Cache keys should distinguish requests with different parameters.
- Expiration should follow the configured TTL for each data category.
- Private or user-specific data must be handled according to the
  project's authorization and data-handling requirements.
- Persistent storage, if selected, requires an explicit policy for
  retention, invalidation, and access control.

## Relationship to ADR-007

ADR-007 records a different historical cache proposal:

| Data category | ADR-007 | ADR-009 |
|---|---:|---:|
| Public metadata | 1 hour | 24 hours |
| Search results | 30 minutes | 6 hours |
| Private data | 5 minutes | 15 minutes |

The proposals also differ in their descriptions of storage.

The current repository checkout does not contain the reference cache
runtime needed to establish which proposal, if either, matches the
implemented system.

Neither set of values should be silently treated as the canonical
runtime configuration. A final cache policy requires implementation
evidence and explicit team review.

## Implementation and Verification

The following details remain unverified:

- Whether the cache uses in-memory storage, SQLite, or another backend.
- Whether SHA-256 is used for cache keys.
- Whether any of the TTL values above are configured.
- Whether private data is cached and how it is protected.
- Whether expiration, invalidation, and persistence are tested.
- Whether cache behaviour is consistent across process restarts.

## Consequences

- Historical cache proposals remain available for review.
- Runtime behaviour must be verified against source code and tests.
- The conflict between ADR-007 and ADR-009 remains unresolved.
- A canonical cache architecture and TTL policy requires an explicit
  team decision.

## References

- [[quota-ledger-and-cache]]
- [[quota-costs]]
- [[srs]]
