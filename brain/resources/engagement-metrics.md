---
title: engagement-metrics
tags: [historical]
record_status: historical-metadata-incomplete
---

# Engagement Analytics Metrics and Aggregations

**Requirement Trace:** FR-4, DR-4  
**Related Notes:** [[oauth-scopes]], [[iso8601-durations]]

## Overview

FR-4 requires analyzing an authorized user's liked videos, subscriptions, and playlists to understand long-term creator engagement, content taxonomy, temporal activity, and video duration preferences.

## Metric Definitions

### 1. Channel Engagement & Share

- Item count per channel: $C_k = |\{i \in S : \text{channel}(i) = k\}|$
- Channel share: $P_k = \frac{C_k}{|S|}$
- Top $N$ channels ranked by $C_k$ descending.

### 2. Category Engagement & Share

- YouTube category IDs mapped to category names (e.g. `27` -> "Education", `28` -> "Science & Technology").
- Category share: $P_c = \frac{C_c}{|S|}$.

### 3. Temporal Trend Bucketing

- Buckets: Weekly (`YYYY-Www`) or Monthly (`YYYY-MM`).
- Uses `snippet.publishedAt` for uploads, or `snippet.publishedAt` in playlist/like associations for added timestamp.
- Aggregate count of interactions per bucket to expose growth or decline trends.

### 4. Duration Preferences

- Metrics: Mean runtime $\mu$, median runtime $M$, minimum and maximum runtime.
- Histogram buckets:
  - Micro / Short: $< 5$ minutes
  - Standard: $5 - 15$ minutes
  - Long-form: $15 - 30$ minutes
  - Extended / Lecture: $\ge 30$ minutes

### 5. Period Comparison

Given period $A$ (e.g., previous quarter/year) and period $B$ (current period):

- Delta channel share: $\Delta P_k = P_k(B) - P_k(A)$
- Delta category share: $\Delta P_c = P_c(B) - P_c(A)$
- Delta average duration: $\Delta \mu = \mu(B) - \mu(A)$

## Current v1.3.1 Implementation Clarification

The historical metric definitions above are retained as design background. The canonical implementation uses the following rules:

- Channel share is calculated using the number of entries with known channels as the denominator.
- Category share uses categorized video entries as the denominator.
- Temporal aggregation supports weekly, monthly and yearly buckets using recorded activity timestamps.
- Duration histogram boundaries are 4, 10, 20, 40 and 60 minutes.
- Duration statistics use available videos with known positive runtimes.
- Period comparisons report channel and category share changes in percentage points.
- User-library activity must not be interpreted as actual watch time.

**Source:** Reference v1.3.1 `src/yt_mcp/core/engagement.py`, `src/yt_mcp/services/engagement.py` and `config.toml`.

### Exact duration histogram intervals

The reference configuration defines duration boundaries
of 4, 10, 20, 40 and 60 minutes.

| Output bucket | Exact interval in seconds |
|---|---|
| `<4min` | 0 < d < 240 |
| `4-10min` | 240 <= d < 600 |
| `10-20min` | 600 <= d < 1200 |
| `20-40min` | 1200 <= d < 2400 |
| `40-60min` | 2400 <= d < 3600 |
| `>60min` | d >= 3600 |

Here, d is the video's duration in seconds.

The lower boundary of each intermediate bucket is inclusive
and the upper boundary is exclusive. Exactly 4, 10, 20 and
40 minutes enter the next bucket.

Although the final output label is `>60min`, the current
reference implementation includes exactly 60 minutes.

Only available liked or playlist videos with known positive
durations contribute to duration statistics. Subscriptions
do not contribute. Missing, zero and negative durations
are excluded.

### Activity timestamp sources

| Activity | Live provider source | Recorded provider source |
|---|---|---|
| Likes | Liked playlist item's `snippet.publishedAt` | Like fixture's `added_at` |
| Subscriptions | Subscription's `snippet.publishedAt` | Subscription fixture's `added_at`, if available |
| Playlist additions | Playlist item's `snippet.publishedAt` | Existing fixture video's `published_at` |

The live provider obtains likes from the liked-videos
playlist and reads the playlist-item timestamp rather than
the video's original upload timestamp.

For subscriptions, the subscription resource timestamp
is used.

For ordinary playlists, the playlist-item timestamp is
passed through `PlaylistEntry.added_at` into
`UserItem.added_at`.

In recorded mode, existing playlist fixtures use video
publication time as a proxy. Newly created simulated
playlist entries receive the current UTC time when listed.
Neither represents independently verified historical
playlist-addition times.

### Temporal aggregation and missing timestamps

- All trend aggregation uses `UserItem.added_at`.
- Weekly buckets use ISO week and ISO week-year.
- Monthly buckets use year and month.
- Yearly buckets use calendar year.
- Naive timestamps are interpreted as UTC.
- Missing timestamps are excluded from trend buckets.
- Missing timestamps are excluded from period-filtered
  results.
- Period starts are inclusive and period ends are exclusive.

These timestamps represent available library activity
metadata, not actual video viewing events or watch time.

### Additional reference source evidence

- `src/yt_mcp/core/engagement.py`
- `src/yt_mcp/services/engagement.py`
- `src/yt_mcp/providers/live.py`
- `src/yt_mcp/providers/recorded.py`
- `config.toml`

These definitions describe the v1.3.1 reference source.
Verification against the integrated team implementation
and its tests remains a subsequent-stage responsibility.

**Requirement:** FR-4.
