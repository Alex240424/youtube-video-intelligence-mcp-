# ADR-007: Cache Storage and TTL

**Status:** Accepted\
**Date:** 2026-11-07\
**Deciders:** Luminous Group\
**Distilled Brain Notes:** [[quota-ledger-and-cache]]

## Context

The project requires caching to reduce repeated YouTube Data API
requests, improve response times, and reduce unnecessary quota usage.

The historical design describes an in-memory, thread-safe LRU cache
with different time-to-live (TTL) values for different data categories.

## Decision

Retain the following values as historical cache-design documentation:

| Data category | Historical TTL |
|---|---:|
| Public metadata | 1 hour |
| Search results | 30 minutes |
| Private data | 5 minutes |

These values describe the historical ADR proposal. They must not be
treated as verified defaults of the current runtime.

The historical design also proposed an in-memory, thread-safe LRU
storage strategy.

## Cache Behaviour

A cache entry should expire after its configured TTL.

Cache keys should distinguish requests with different parameters so
that results from one request are not incorrectly reused for another.

Private or user-specific information requires particular care.
Caching such information must follow the project's authorization
and data-handling requirements.

## Implementation and Verification

The current repository checkout does not contain the reference cache
implementation.

The following details therefore remain unverified:

- Whether an in-memory LRU cache exists.
- Whether the cache is thread-safe.
- Whether the TTL values above are configured.
- Whether private data is cached.
- Whether cache invalidation and expiration are tested.
- Whether cache state survives process restarts.

ADR-009 records a different historical set of TTL values and storage
options. The conflict between the two historical designs has not been
resolved by runtime evidence.

## Consequences

- Historical TTL values remain documented for traceability.
- Actual runtime cache behaviour must be established from implementation
  and tests.
- Conflicting historical cache proposals must not be silently treated
  as a single verified design.
- A canonical cache policy requires explicit team review.

## References

- [[quota-ledger-and-cache]]
- [[quota-costs]]
- [[srs]]
