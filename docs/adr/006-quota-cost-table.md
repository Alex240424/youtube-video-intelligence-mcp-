# ADR-006: Application-Level Quota Credit Model

**Status:** Accepted\
**Date:** 2026-11-07\
**Deciders:** Luminous Group\
**Resolves:** OPEN-7\
**Affected Specs:** L5, CON-3\
**Distilled Brain Notes:** [[quota-costs]], [[quota-ledger-and-cache]]

## Context

The project requires application-level quota governance to prevent
excessive YouTube Data API usage and provide predictable cost estimates
for tool operations.

The historical design introduced local application credit weights.
These weights are an application-level accounting model and must not
be confused with Google's official YouTube Data API quota costs.

Google assigns quota costs to API methods independently of any local
application credit model.

## Decision

Retain the historical application-level credit model as a documented
design:

| Operation category | Historical application credits |
|---|---:|
| List operations | 1 |
| Search operations | 100 |
| Insert operations | 50 |

The historical application budget was 10,000 credits per day.

These values describe local application credits only. They do not
represent Google's official API quota costs or the remaining quota
available in a Google Cloud project.

The application should verify the estimated local credit cost before
executing an operation and maintain accounting records for usage.

## Google API Quota Distinction

The official Google API quota costs documented in the project research
are different:

| API method category | Google API quota cost |
|---|---:|
| Common list methods, such as `videos.list` and `channels.list` | 1 unit |
| Playlist insert methods, including `playlists.insert` | 50 units |
| `search.list` | 1 unit per call; separate bucket |
| `videos.insert` | 1 unit per call; separate bucket |

Google documents three default daily quota buckets:

- `search.list`: 100 calls per day, at 1 unit per call.
- `videos.insert`: 100 calls per day, at 1 unit per call.
- All other endpoints combined: 10,000 units per day.

The two separate method buckets must not be added to or confused with
the shared 10,000-unit bucket. These default allocations are subject
to change.

Google quota allocation and consumption are associated with the
Google Cloud project. The local application budget must not be treated
as proof of the remaining Google quota.

## Implementation and Verification

The current repository checkout does not contain the reference runtime
implementation for the quota configuration, pre-call guard, or
persistent usage ledger.

Consequently, the following implementation details remain unverified:

- Whether the historical credit weights are still configured.
- Whether a pre-call quota guard is implemented.
- Whether usage is persisted across process restarts.
- Whether daily limits and reset behaviour are enforced.
- Whether application credits are reconciled with Google API quota
  consumption.

The historical design is retained as documentation, not as evidence
that these mechanisms are currently implemented.

## Consequences

- Local application credits provide a separate accounting abstraction.
- Google API quota costs must be tracked independently.
- Application-level limits cannot guarantee that Google project quota
  will not be exhausted.
- Runtime implementation and tests are required before claiming that
  quota enforcement is operational.

## References

- [[quota-costs]]
- [[quota-ledger-and-cache]]
- [[srs]]
- [YouTube Data API Quota Costs](https://developers.google.com/youtube/v3/determine_quota_cost)
