# Phase 6 performance and evaluation — canonical v1.3.1

**Status (Task 4b, 30 November 2026):** Historical Linux and Windows recorded runs and a historical opt-in live pilot exist. A fresh Windows recorded run and offline ranking re-evaluation are complete at base commit `66507ff`. Team target agreement, independent human label review, broader live sampling and full multi-authorized-user scope remain open. No production source, dependency or configuration change. Source of requirements: `docs/specifications/Youtube_MCP_SRS(6).pdf`, sections 6.9–6.13, 8.3 (TR-5–7), open issues OPEN-10 and OPEN-12. This is a team-review draft, not an instructor acceptance certificate.

## 1. Method (TR-5 / NFR-PERF)

The revised SRS explicitly leaves response-time targets to team agreement. `evaluation/performance_targets.json` proposes separate recorded and live p95 thresholds; these are engineering choices, not instructor requirements. Tests exercise the canonical JSON-RPC handler including serialization/parsing of its tool envelope. They exclude subprocess startup, stdio transport, client-model inference and human approval time. Recorded mode uses rich synthetic fixtures (15 videos, 3 channels), not a production-sized library or a network simulation. Each tool has 30 independent pairs; construct fresh provider/cache/registry before timing, invoke once cold, immediately repeat identical inputs warm. No account write, no external credentials and no network. The proposal tool generates local transient proposals only. Timing uses monotonic `perf_counter_ns`. Median and nearest-rank p95 (ceil(.95*n), the 29th sample for n=30) use successful calls; failures stay in attempted count and quota sums. A target comparison fails if any call errors. A fast empty result is not a ranking-quality pass.

Environment: Linux x86_64, Python 3.13.5, five logical CPUs visible. Timestamp and config/fixture SHA-256 in `evaluation/recorded_benchmark.json`; raw per-call measurements also in CSV. Default live mode deliberately uses just one pair per tool to reduce cost, so its p95 is a single observation per state, not a stable tail estimate. Live timings require the user's local configured API/OAuth. Do not extrapolate recorded times to real YouTube.

## 2. Historical Linux offline measurements

420/420 successful tool envelopes (7 tools × 30 pairs × 2 states). All fourteen groups were below provisional recorded p95 targets. The rich fixture FR-1 seed returned zero recommendations from 13 candidates, FR-2 returned one, recommendation returned four, and playlist planning was feasible. These output-quality differences are included in the raw report.

| Tool | Cold median ms | Cold p95 ms | Warm median ms | Warm p95 ms | Local credits cold → warm | Warm hits | Provisional p95 target ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| `get_video_details` | 0.19 | 0.40 | 0.14 | 0.25 | 1 → 0 | 1 | 100 |
| `find_similar_videos` | 1.55 | 2.73 | 1.36 | 1.89 | 203 → 0 | 5 | 250 |
| `find_similar_channels` | 11.71 | 13.19 | 11.49 | 12.90 | 410 → 0 | 14 | 500 |
| `recommend_videos` | 1.25 | 2.08 | 1.05 | 1.47 | 108 → 3 | 6 | 250 |
| `analyze_engagement` | 0.37 | 0.69 | 0.30 | 0.45 | 5 → 3 | 2 | 250 |
| `plan_playlist` | 1.94 | 2.95 | 1.83 | 2.37 | 201 → 0 | 3 | 500 |
| `analyze_playlist` | 0.26 | 0.59 | 0.17 | 0.33 | 2 → 0 | 2 | 100 |

Total simulated credits over 30 independent cold suites = 27,900; warm suites = 180, a 99.35% reduction. One suite: 930 → 6 credits. This is a repeated synthetic workload with caches retained between paired calls; it is not a single real-day ledger and is not evidence that all real requests become free. Private live playlist entries are deliberately not cached; live recommendation/analytics must still read private library data. The small synthetic dataset and repeated requests favor cache reuse. All credits use the local conservative weighted scheme, not Google's actual quota dashboard.

## 3. Ranking evaluation (TR-7 / NFR-ACC)

`fixture_ranking_labels.json`: 6 seeds, 48 explicitly labeled candidate pairs (42 video + 6 channel), including negative-only baking seeds. Labels were assigned from fixture titles/descriptions before invoking the evaluator; AI-assisted single-rater judgments, not independent human gold labels. Binary topical relevance: direct same topic or specified relevant prerequisite, not teaching quality/style or language accuracy. `historical_live_ranking_labels.json`: actual returned results from two user-supplied FR-2 reports (v1.3.0) and a user-reported Phase 5 FR-1 result (v1.3.1). These labels are post hoc, with limited public metadata, not a blind sample. Historical results are from earlier versions; they must not be presented as fresh live evaluation of the current integrated runtime.

P@5 = relevant among returned top 5 / 5, with unfilled slots counted as zero. Returned precision = relevant / returned (undefined when empty). Coverage@5 = returned / 5. For the complete fixture universe, the script also reports attainable precision (relevant returned / min(K, number of relevant available)), and correctly abstaining on negative-only cases. No recall claim on live returned-only lists. Never combine fixture and live results into one accuracy claim.

| Dataset/seed | Relevant/returned | P@5 | Comment |
|---|---:|---:|---|
| Fixture video: Quantum Mechanics | 0/0 | 0% | Missed all 11 labeled relevant candidates |
| Fixture video: Linear Algebra for Quantum Computing | 1/1 | 20% | Sparse retrieval; 13 relevant available |
| Fixture video: Baking | 0/0 | 0% | Correct abstention, no relevant available |
| Fixture channel: Synthetic Education | 1/1 | 20% | Only one relevant channel available |
| Fixture channel: Quantum Lab | 1/1 | 20% | Only one relevant channel available |
| Fixture channel: Daily Baker | 0/0 | 0% | Correct abstention |
| Historical live FR-1: neural networks | 5/5 | 100% | One seed, metadata-only |
| Historical live FR-2: 3Blue1Brown | 4/5 | 80% | freeCodeCamp only partially relevant |
| Historical live FR-2: freeCodeCamp | 4/4 | 80% | Four results, one slot unfilled |

Fixture aggregate: 3/3 relevant returned; 3/30 requested slots; 10% fixed-slot micro P@5. FR-1 has very low coverage even for positive seeds. The lexical TF-IDF floor and small homogeneous corpus can exclude related candidates; corpus-dependent behavior requires further investigation, not threshold tuning on this evaluation set. Channel fixture ceiling is low due to the three-channel corpus. Historical live FR-1 5/5; FR-2 8/9 returned (88.9%), 8/10 slots (80%). Combined historical live 13/14 returned (92.9%), 13/15 slots (86.7%). No statistical generalization from three live seeds. Prior live reports also show misclassified real-analysis/calculus terms, limited candidate sampling and generic topic labels. Keep all limitations and seek independent team label review. No ranking algorithm modified to inflate scores. `scripts/phase6_ranking.py` recomputes metrics offline; `evaluation/ranking_results.json` records actual outcomes.

## 4. Concurrency (TR-6 / NFR-SCAL)

Two threads each own a separate registry, cache and `YouTubeProvider` with explicit synthetic mock authorization and HTTP MockTransport. A barrier inside the first authenticated call demonstrates overlapping requests; each worker makes 10 subscription and 10 public-video requests. Two guard instances share one temporary SQLite quota database. Each session sees its own synthetic channel and same-key cache probe, never the other's value. Each session 20 requests, 11 mock attempts/credits, 9 cache hits; aggregate 40 requests, 22 credits, 0 outstanding reservations. Private subscriptions uncached. Cross-namespace access to another proposal is denied; identical ordered content is hash-bound to distinct namespaces. A simultaneous 8-credit reservation race against a separate 10-credit cap admits one, rejects one, final spent 8 and remaining 2. All temporary state removed. Test uses no real accounts.

**Important boundary:** Canonical production stdio server loads one `anon` local OAuth session; the separate mock sessions are an injected test architecture, not an exposed live multi-user service. Global project quota/by-tool totals are intentionally shared, while recent charges are filtered by namespace. Cache isolation depends on separate instances, not on safe multi-tenant shared cache. Multi-process ledger coordination is implemented through SQLite, but this test uses threads with distinct guard instances, not separate OS processes. Full NFR-SCAL-1/2 and TR-6 acceptance for real independent authorized users remains partial. Agree local single-user scope with team/instructor or implement and test a proper multi-user deployment; do not falsely certify it.

## 5. Reliability (NFR-REL, NFR-AVAIL)

Eight targeted canonical tests passed, including configured timeout values, bounded transient retries, network ReadTimeout, circuit breaker, recovery, deleted video, auth/read-only scopes and HTTP negative matrix. See `evaluation/reliability_checks.txt`. Delays are mocked or bypassed in tests; no real service disruption. Existing Phase 4 write-journal and approval regression tests remain unchanged. Real Phase 5 product workflow: 507 conservative credits (1 seed, 202 discovery, 101 proposal, 201 create, 2 closing analysis), three videos/1,737 seconds/three channels, no uncertain writes. This is user-reported live evidence, not a timed benchmark. Do not intentionally disrupt a real playlist write.

## 6. Compliance gates

| Requirement | Evidence | Remaining |
|---|---|---|
| NFR-PERF-1, TR-5 | Fresh Windows 420 recorded measurements plus historical runs and provisional thresholds | Team agrees targets; broader live timing and stable tail estimates |
| NFR-PERF-2 | Seven read/proposal tools measured; real workflow quota recorded | Historical live pilot only; broader live latency and creation latency not established |
| NFR-SCAL-1/2, TR-6 | Two isolated synthetic mock sessions, namespace isolation and race | Full real multi-authorized-user architecture/scope not certified |
| NFR-ACC-1/2, TR-7 | Labeled fixture pairs, historical live output labels, reproducible P@5 | Independent labels and wider real seeds; sparse fixture retrieval disclosed |
| NFR-REL / NFR-AVAIL | 8 targeted mocked checks plus full suite | No live fault injection |
| NFR-COMPAT | Canonical protocol 2024-11-05; prior user Claude tests | Native skill discovery not established |

## 7. Reproduce and collect remaining evidence

See `docs/phase6_execution.md`. No dependency installation or runtime version change. Keep personal live files outside the public repo; benchmark exports only timing/status/counts/credits, not private titles, IDs, OAuth tokens or proposal content. Team review, genuine issue/PR links, and final evaluation sign-off are open. No new live API request was made in this evaluation environment.

## Historical Phase 7 evidence supplement

Windows recorded 420/420 and live pilot 12/12 succeeded, all observed groups within provisional targets. Mock concurrency and ranking reproduced. See [consolidated evidence](evaluation_summary.md) and `evaluation/phase6_windows_*.json`. Team targets/labels/scope and live p95 remain pending; this paragraph is historical, and current GitHub evidence is recorded below. Historical “pending Windows/live” statements above describe the earlier authoring run, not current status.

## Task 4b fresh Windows evidence

See `docs/evaluation_summary.md` for the current per-tool medians and nearest-rank p95. The fresh run measured 420/420 successful calls across 7 tools, 30 cold/warm pairs per tool, and all 14 groups met provisional targets. Zero skips; 28,080 simulated credits; 930 cold versus 6 warm credits per seven-tool suite. The fresh raw files are `evaluation/phase6_windows_recorded.json` and `evaluation/phase6_windows_recorded.csv`. The older Windows raw files are archived locally; the Linux raw files and Linux graphs remain historical.

Fresh ranking (`evaluation/phase6_windows_ranking.json`) matches the archived `evaluation/ranking_results.json`: synthetic 3/30 fixed slots (10%), historical 13/15 (86.67%). The historical portion re-scores stored results, not live retrieval. Low fixture FR-1 coverage remains open. No ranking code or label file changed in this task.

Current local regression evidence: 261 passed, 1 skipped, 68 subtests passed; scanner zero violations. Task 4a PR #43 is merged; regression fixes are in main at `9beae9d`. Task 4b PR #45 was reviewed and approved by `anishnagubandi` and merged at commit `1b9d29d`; incomplete independent public metadata verification and broader live validation remain open. See the consolidated evidence for the AI-assisted label assessment and unresolved independent human review.
