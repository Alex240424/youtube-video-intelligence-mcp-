# ADR-007: TF-IDF + Multi-Signal Similarity Algorithm

**Status:** Historical accepted record; reference reconciliation proposed\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** CON-2, FR-1, FR-2, FR-3\
**Affected Specs:** L4-04, L4-05, L4-06\
**Distilled Brain Notes:** [[similarity-techniques]]

## Context
YouTube Data API v3 does not expose a similarity or recommendation endpoint. Watch history is excluded (CON-2). We need a pure in-process algorithm driven only by structured metadata (title, tags, description, category, channel, duration, language).

## Historical decision (not current defaults)
1. **Text signal:** Smoothed sublinear TF-IDF vectors with L2 normalisation (SPEC-L4-04), with document weighting: title × 3, tags × 2, description × 1 (up to 1000 chars). Query builder outputs up to 2 search queries from tokenized safe terms (SPEC-L4-03).
2. **Multi-signal scoring (SPEC-L4-05):** Combine text, category, channel, duration (log-ratio capped at ln(4)), and language signals. Missing signals are excluded and remaining weights renormalized.
3. **Default signal weights:** text 0.60, category 0.10, channel 0.10, duration 0.10, language 0.10.
4. **Recommendation:** User taste-profile centroid (mean TF-IDF vector over liked videos), combined with channel and category preference signals and duration IQR filtering (CON-2, SPEC-L4-06).

## Historical consequences
- Watch history never required; privacy maintained by design.
- Historical P@5 >= 0.60 target; achievement was not established by the recorded fixture evaluation.

## Reference reconciliation — Task 2c (2026-11-28)

The historical weights and document construction above are not the
configured v1.3.1 service defaults. See ADR-014 for bounded discovery.

Smoothed sublinear TF-IDF uses `idf = ln((1+N)/(1+df))+1` and
`tf_weight = 1+ln(tf)` with L2 normalization. Cosine is the sparse dot
product; an empty vector yields zero. The video document assigns each
title term weight 8, tag terms at least 4 (not cumulative per repeated
tag), and adds 1 for corroborating cleaned description terms. Description
alone is a fallback only for missing title/tag anchors. Promotional
segments are removed and the cleaned description is capped at 1000 chars.

| Video signal | Historical | Reference config |
|---|---:|---:|
| Text | 0.60 | 0.75 |
| Category | 0.10 | 0.075 |
| Channel | 0.10 | 0.025 |
| Duration | 0.10 | 0.075 |
| Language | 0.10 | 0.075 |

The video and channel multi-signal scorers renormalize active weights;
zero text overlap is not a missing signal. Duration similarity uses
`max(0, 1 - min(abs(ln(candidate/seed)), ln(4))/ln(4))` for positive
durations. The reference video service passes configured weights rather
than relying on the scoring helper's historical fallback constants.
Video admission requires shared anchors (generic terms alone cannot
qualify when stronger seed anchors exist) and text cosine at least 0.12.

Recommendations use unique available liked and playlist videos plus
subscription channel metadata. Cold-start threshold is 10 distinct
available videos plus subscription entries combined. The taste centroid
and creator/category/duration signals use the library, never watch
history. Reference weights are text 0.60, creator 0.15, category 0.10,
duration 0.15. Duration quartiles affect a soft preference score, not a
hard filter. Unlike FR-1, the recommendation scorer does not renormalize
missing signals or impose the same text admission threshold.

Evidence: `config.toml`, `src/yt_mcp/core/text.py`,
`src/yt_mcp/core/similarity.py`, `src/yt_mcp/services/similar_videos.py`,
`src/yt_mcp/services/similar_channels.py`,
`src/yt_mcp/services/recommendation.py`, and [[canonical-video-relevance]].

The earlier P@5 target is not demonstrated by the reference fixture
results. See ADR-014 for evaluation evidence and limitations. Reference
source inspected; integrated tests and team acceptance remain pending.
Issue #25.
