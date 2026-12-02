# ADR-005: Category Semantics and Temporal Aggregation for FR-4

**Status:** Historical accepted record; reference reconciliation proposed\
**Date:** 2026-11-07\
**Deciders:** Team\
**AI assistance:** Antigravity (drafting assistance)\
**Requirements Trace:** D-5, OPEN-6, FR-4.2, FR-4.3\
**Distilled Brain Notes:** [[engagement-metrics]]

## Context
FR-4 requires engagement analysis covering categories and temporal trends over time. We must clarify the mapping of category IDs, the time-bucket granularity, and which timestamps are extracted from YouTube Data API items.

## Historical decision (not current defaults)
1. **Category Mapping:**
   - YouTube returns numeric category IDs in video snippets (e.g. `10` = Music, `27` = Education, `28` = Science & Technology).
   - The Engagement Analyzer maps IDs to canonical display labels using an internal lookup table, preserving unknown IDs gracefully (e.g. `"Category 42"`).
2. **Temporal Trend Granularity:**
   - Granularity is selectable via `granularity` parameter: `"monthly"` (default, format `YYYY-MM`) or `"weekly"` (format `YYYY-Www`).
3. **Timestamp Source:**
   - For user likes and playlist items, the item snippet provides `publishedAt` representing the time the video was added to the playlist / liked collection.
   - For channel uploads, `publishedAt` reflects the video release timestamp.
   - Timestamps are parsed to ISO 8601 UTC. Items missing timestamps or with unparseable values are excluded from time-series charts without failing the request.

## Historical consequences
- Positive: Clean, interpretable charts and tables for conversational LLM summaries.
- Negative: Historical data prior to account activity cannot be inferred.

## Reference reconciliation — Task 2c (2026-11-28)

OPEN-6 and FR-4: retain category IDs as strings in `category_id`, including
unknown nonempty IDs; do not claim automatic display-name mapping. A
subscription has no video category or duration. Channel shares use known
channel entries (grouped by title in the reference); category shares use
categorized video entries. Missing/unavailable categories and timestamps
are counted separately. Repeated library entries are activity records, not
necessarily unique videos or viewing events. Top lists default to 10;
full distributions support period comparison in percentage points.

`analyze_engagement` accepts `scope` = `all` (default), `likes`,
`subscriptions`, or `playlists`; `bucket` = `week`, `month` (default), or
`year`. Week uses ISO week-year and week number, month `YYYY-MM`, year
`YYYY`. Optional `period_a` and `period_b` each require start and end;
`period_b` requires `period_a`. Invalid ranges are `INVALID_INPUT`.
Periods are start-inclusive/end-exclusive; naive timestamps are treated as
UTC. The core buckets use the timestamp's existing calendar fields, so
non-UTC aware offsets should be tested at boundary dates before asserting
universal UTC normalization.

| Activity | Live timestamp | Recorded timestamp |
|---|---|---|
| Like | Liked playlist item `snippet.publishedAt` | Fixture `added_at` |
| Subscription | Subscription `snippet.publishedAt` | Fixture `added_at` when present |
| Playlist item | Playlist item `snippet.publishedAt` | Existing fixture video `published_at`; simulated new entries use current UTC when listed |

Aggregation uses `UserItem.added_at`. Missing timestamps are excluded from
trends and period-filtered results. Recorded playlist times are proxies,
not independently observed addition times. No watch time is inferred.

Only available liked/playlist videos with positive known duration enter
statistics. Exact duration intervals in seconds (d):

| Bucket | Interval |
|---|---|
| `<4min` | `0 < d < 240` |
| `4-10min` | `240 <= d < 600` |
| `10-20min` | `600 <= d < 1200` |
| `20-40min` | `1200 <= d < 2400` |
| `40-60min` | `2400 <= d < 3600` |
| `>60min` | `d >= 3600` |

Exactly 60 minutes enters the final bucket despite its label. Empty
periods yield an explicit empty comparison and unavailable duration
statistics rather than invented values. Library default limits are 100
likes, 100 subscriptions, 10 playlists and 100 items per playlist;
coverage/truncation flags qualify any conclusions.

Sources: `config.toml`, `src/yt_mcp/core/engagement.py`,
`src/yt_mcp/services/engagement.py`, `src/yt_mcp/providers/live.py`,
`src/yt_mcp/providers/recorded.py`, `src/yt_mcp/tools/definitions.py`,
`src/yt_mcp/tools/registry.py`, `tests/test_engagement.py`,
and [[engagement-metrics]] (Task 1c, PR #13).

Reference source inspected; team ratification and integrated verification
of missing data, boundaries, period comparisons and coverage remain pending.
Issue #25.
