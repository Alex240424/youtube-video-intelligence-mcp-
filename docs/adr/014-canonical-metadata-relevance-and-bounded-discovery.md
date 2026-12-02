# ADR-014: Metadata relevance and bounded discovery

**Status:** Proposed ratification of observed v1.3.1 reference behavior.\
**Draft date:** 2026-11-27. **Reconciliation date:** 2026-11-28.\
**Issue:** #25. **Decision:** Pending independent team review.\
**Requirements:** FR-1, FR-2, FR-3; OPEN-5, OPEN-12, NFR-ACC, TR-7.

## Context

Historical ADRs use overlapping numbers and conflicting defaults. Refer
by filename: `004-result-count-boundaries.md`,
`005-category-semantics-and-temporal-buckets.md`,
`007-tfidf-multi-signal-similarity.md`. This proposal documents inspected
reference code, not an already integrated or approved team implementation.
The original revised SRS remains authoritative; `docs/srs.md` is its
working companion. Task 1c (Issue #11, PR #13) supplies research evidence.

## Proposed reference design

### Result boundaries (OPEN-5)

All three discovery/recommendation tools use integer `max_results`,
default 10, inclusive 1–25. Return fewer results when there are insufficient
candidates; no obligation to fill slots. Invalid parameters produce
`INVALID_INPUT`. See the result-count ADR for schema/registry evidence.

### FR-1: Similar videos

Fetch the seed and up to 50 items from its uploads playlist. Execute up to
2 metadata-derived searches (25 results per query). Deduplicate IDs,
exclude the seed, prioritize search IDs and cap candidate metadata fetch
at 100. Require topical anchor overlap and text cosine >= 0.12; reject
weak-only overlap when the seed has stronger anchors. Use TF-IDF with
corroborating description evidence; the configured multi-signal weights
are 0.75 text, 0.075 category, 0.025 channel, 0.075 duration and 0.075
language. Renormalize available signals; sort score descending and video
ID ascending for ties. Return explanations and candidate/drop counts.

### FR-2: Similar channels

Resolve ID, handle or supported channel URL. Fetch up to 150 seed uploads
and evenly sample up to 45; select diverse subject queries using title
support, classification and brand filtering rather than hard-coded channel
recommendations. Up to 4 searches (25 video results each), initially two,
with fallback if qualified results are insufficient. Independently sample
at most 20 candidate channels, up to 15 uploads each from a window of 50.
Do not use search-result videos alone as independent ranking evidence.

Require available sampled uploads, at least min(2, sample size) matching
uploads, overlap fraction >= 0.25 and text similarity >= 0.12. Additional
shared-term and specific-subject gates reject weak candidates. When
classified subjects exist, text = 0.65 lexical + 0.35 subject similarity;
otherwise use lexical evidence. Lexical text combines 0.60 global cosine
and 0.40 max(global, best cluster cosine). Final configured weights:

| Signal | Weight |
|---|---:|
| Text | 0.75 |
| Topics (Jaccard) | 0.10 |
| Duration | 0.025 |
| Language | 0.05 |
| Country | 0.025 |
| Size (subscriber count) | 0.05 |

Renormalize available signals, sort score descending then channel ID
ascending, exclude the seed and return reasons plus sampling and rejection
diagnostics. Missing usable seed metadata/topics produces `NOT_ENOUGH_DATA`;
unresolved seed produces `NOT_FOUND_OR_PRIVATE`. Classifier gaps and
sampling bias remain limitations.

### FR-3: Recommendations

Build a preference centroid from unique available liked and playlist
videos and subscription channel metadata. Bound library retrieval to 100
likes, 100 subscriptions, 10 playlists and 100 items per playlist by
default. Cold-start minimum is 10 distinct available videos plus
subscription entries combined; otherwise return `NOT_ENOUGH_DATA`.
Search once using top preference terms (up to 25 results), sample up to
10 uploads per top 3 creators, deduplicate and fetch at most 50 candidate
IDs. Exclude known library video IDs, including playlist IDs whose metadata
is unavailable. Score text/creator/category/duration with weights
0.60/0.15/0.10/0.15; duration range is a soft score, not a hard filter.
Sort by score then ID descending in the reference. FR-3 has no FR-1-style
minimum cosine gate; do not claim all returned recommendations have
independently verified relevance. Report basis and truncation; no watch
history is requested.

## Evaluation boundary (OPEN-12, TR-7)

Fixed-slot P@5 = relevant returned / five slots per seed; unfilled slots
count as zero. Returned precision uses returned items as denominator;
coverage uses returned items / requested slots. Empty returned lists do
not establish perfect returned precision.

| Offline evidence | Relevant / returned | Fixed slots | Micro P@5 |
|---|---:|---:|---:|
| Synthetic video | 1/1 | 15 | 6.67% |
| Synthetic channel | 2/2 | 15 | 13.33% |
| Synthetic combined | 3/3 | 30 | 10% |
| Historical live channel | 8/9 | 10 | 80% |
| Historical live combined | 13/14 | 15 | 86.67% |

Synthetic video retrieval recovered 1 of 24 labeled positive pairs;
negative-only seeds can abstain. Historical channel seeds and returned
scores are in [[channel-subject-discovery]]. Historical labels are
AI-assisted assessments awaiting independent review; returned-list-only
samples cannot establish recall or general accuracy. The synthetic P@5
results do not meet the historical 0.60 target. Do not tune on evaluation
labels and then present the same results as independent validation.

## Evidence and acceptance gates

Reference sources (not claims of files already integrated):

- `config.toml`, `src/yt_mcp/core/text.py`, `core/similarity.py`,
  `core/channel_subjects.py` (core paths relative to `src/yt_mcp/`).
- `src/yt_mcp/services/similar_videos.py`, `similar_channels.py`,
  `recommendation.py` (service paths relative to `src/yt_mcp/services/`).
- `src/yt_mcp/tools/definitions.py`, `src/yt_mcp/tools/registry.py`.
- `tests/test_v13_subjects.py`, `tests/test_similarity.py`,
  `tests/test_recommendation.py`, `tests/test_canonical_regressions.py`,
  `tests/test_yt_mcp_server.py`, `tests/test_phase6_evaluation.py`.
- `evaluation/ranking_results.json`, `scripts/phase6_ranking.py`,
  `docs/srs.md` (reference OPEN-5 and OPEN-12), `docs/traceability.md` (TR-7).

Brain: [[channel-subject-discovery]], [[canonical-video-relevance]],
[[similarity-techniques]], [[engagement-metrics]]. FR-4 policy is in
`005-category-semantics-and-temporal-buckets.md` (OPEN-6).

Source inspection supports the described reference defaults. Re-run
recorded-mode boundary, relevance, recommendation, and engagement tests
after integration; evaluate ranking against independently reviewed labels
in Stage 4. Approval of this proposal and integrated verification remain
pending. No current team runtime or general accuracy claim is made.
