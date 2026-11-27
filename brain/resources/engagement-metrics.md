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
