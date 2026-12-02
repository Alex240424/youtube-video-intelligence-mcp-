# ADR-003: Centralized Quota Cost Configuration Table

**Status:** Accepted\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** ADR-005 (scope clarification), OPEN-15\
**Affected Specs:** L0, L5, CON-3\
**Distilled Brain Notes:** [[quota-costs]], [[quota-and-performance-governance]]

## Context

YouTube Data API v3 quota costs vary by method. The project also uses
internal application credit weights for conservative pre-call budgeting.
These two accounting systems must not be confused.

In particular, `search.list` consumes one Google API quota unit per call,
while the historical project assigns it 100 local application credits.

## Decision

### 1. Official Google API quota costs

| API method | Google quota units per call |
|---|---:|
| `videos.list` | 1 |
| `videos.insert` | 1 (separate bucket) |
| `channels.list` | 1 |
| `playlists.list` | 1 |
| `playlistItems.list` | 1 |
| `subscriptions.list` | 1 |
| `search.list` | 1 |
| `playlists.insert` | 50 |
| `playlistItems.insert` | 50 |

The default daily allocation has three separate buckets: 100 calls per
day for `search.list` (1 unit per call), 100 calls per day for
`videos.insert` (1 unit per call), and 10,000 units per day combined
for all other endpoints. These allocations are subject to change.

### 2. Historical project application credit weights

| Operation class | Local application credits |
|---|---:|
| List | 1 |
| Search | 100 |
| Insert | 50 |

These are internal project weights used for conservative application-level
budgeting. They are not Google's actual API quota costs.

The historical 10,000-credit application budget is not evidence of the
remaining Google Cloud API quota.

### 3. Configuration and enforcement

The project design calls for centrally configurable method costs and
pre-call budget estimation. The revised SRS records local weights of
1/100/50 as a proposed engineering decision under OPEN-7.

The current checkout does not contain the quota configuration or runtime
implementation. Therefore, the configuration mechanism, enforcement,
and actual budget accounting remain unverified.

## Consequences

- Google API quota reporting can be distinguished from local application
  budget accounting.
- Search operations retain a conservative local weight without
  misrepresenting Google's official API cost.
- Google may change quota costs or limits; official documentation must
  be checked before release.
- Implementation and enforcement claims require source-code and test evidence.

## Verification and References

Official Google documentation:

- https://developers.google.com/youtube/data/determine_quota_cost
- https://developers.google.com/youtube/data/getting-started
- https://developers.google.com/youtube/data/revision_history

Project evidence:

- `brain/resources/quota-costs.md`
- `docs/srs.md` (OPEN-7)

Implementation status: unverified in the current repository checkout.
