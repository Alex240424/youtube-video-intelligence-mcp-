---
title: quota-costs
tags: [historical]
record_status: historical-metadata-incomplete
---
# YouTube Data API v3 Quota Costs and Governance

> **Research update (2026-11-28):** Google API quota costs and application-level credit weights are different. Historical application weights are retained separately below.

**Requirement Trace:** CON-3, FR-0.3, NFR-QUO-1..5, TQ-6

**Related Notes:** [[provider-interface]], [[quota-and-performance-governance]]

## 1. Google API Quota Costs

Google documents a default 10,000-unit daily allocation for most API operations and a separate daily limit of 100 calls for `search.list`.

Relevant method costs:

| API Method | HTTP Verb | Google Quota Cost |
|---|---|---:|
| `videos.list` | GET | 1 |
| `channels.list` | GET | 1 |
| `playlists.list` | GET | 1 |
| `playlistItems.list` | GET | 1 |
| `subscriptions.list` | GET | 1 |
| `search.list` | GET | 1 |
| `playlists.insert` | POST | 50 |
| `playlistItems.insert` | POST | 50 |

The separate `search.list` daily call limit must not be confused with its quota cost of one unit per call.

Quota is shared at the Google Cloud project level. Daily quotas reset at midnight Pacific Time.

## 2. Historical Application Credit Weights

The project historically documented these conservative internal weights:

| Operation | Local Application Credits |
|---|---:|
| List operations | 1 |
| Search operations | 100 |
| Insert operations | 50 |

These are application-level weights, not Google's actual API quota costs.

In particular, the application assigning 100 credits to search does not mean Google charges 100 quota units for `search.list`.

The historical 10,000-credit application budget must not be treated as proof of the actual Google Cloud quota remaining.

## 3. Quota Governance Design

The historical project design describes:

1. Estimating workflow costs before provider calls.
2. Rejecting workflows exceeding the remaining local budget.
3. Recording API usage in a quota ledger.
4. Avoiding unnecessary requests through caching.
5. Maintaining centrally configurable API method weights.

These are documented design expectations. Their implementation cannot be verified from the current repository because the referenced application source files are absent.

## 4. Caching Considerations

A cache hit can avoid making a new API request and therefore avoid consuming quota for that request.

However, cache persistence, TTL values, invalidation and performance effects require implementation evidence.

The historical one-hour cache TTL is not confirmed as a current implementation default.

## 5. Verification Limitations

The current repository does not contain the referenced quota configuration, persistent quota implementation or provider cache implementation.

Therefore:

- Persistent quota accounting is unverified.
- Cache persistence is unverified.
- Cache hit behaviour is unverified.
- Local budget enforcement is unverified.
- Performance improvements are unverified.

These design expectations must not be represented as implemented features without source-code and test evidence.

## 6. Official References

1. YouTube Data API Quota Calculator:
   https://developers.google.com/youtube/data/determine_quota_cost

2. YouTube Data API Overview:
   https://developers.google.com/youtube/data/getting-started

3. YouTube Data API Revision History:
   https://developers.google.com/youtube/data/revision_history

## Related Notes

[[oauth-scopes]]
[[oauth-refresh-and-local-state]]
[[quota-and-performance-governance]]
[[provider-interface]]
