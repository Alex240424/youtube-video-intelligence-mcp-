# Consolidated evaluation evidence — v1.3.1

Updated 30 November 2026 for Task 4b (issue #44), evaluated from commit `66507ff97af5ef4ced85b0c937b1ad51275ccc5f`. Linux results are historical authoring-environment measurements; the Windows recorded columns now use the fresh Task 4b run. The earlier Windows raw files are preserved in the local evaluation archive outside the repository. The historical live pilot is user-reported prior evidence, not a new run. Raw live JSON/CSV remain outside the repository. The fresh configuration and fixture hashes differ from historical hashes; an AI-assisted comparison found that LF-to-CRLF conversion of the reference files reproduces the fresh hashes. This is consistent with line-ending conversion, not a demonstrated semantic change. Recorded JSON and CSV are in `evaluation/`.

## Recorded benchmark (milliseconds)

| Tool | Linux cold median/p95 | Linux warm median/p95 | Fresh Windows cold median/p95 | Fresh Windows warm median/p95 | Provisional target |
|---|---:|---:|---:|---:|---:|
| `get_video_details` | 0.19 / 0.40 | 0.14 / 0.25 | 0.51 / 0.80 | 0.32 / 0.63 | 100 |
| `find_similar_videos` | 1.55 / 2.73 | 1.36 / 1.89 | 2.94 / 6.60 | 2.45 / 5.99 | 250 |
| `find_similar_channels` | 11.71 / 13.19 | 11.49 / 12.90 | 17.84 / 25.02 | 17.52 / 23.81 | 500 |
| `recommend_videos` | 1.25 / 2.08 | 1.05 / 1.47 | 1.72 / 2.88 | 1.46 / 2.70 | 250 |
| `analyze_engagement` | 0.37 / 0.69 | 0.30 / 0.45 | 0.52 / 1.49 | 0.42 / 1.25 | 250 |
| `plan_playlist` | 1.94 / 2.95 | 1.83 / 2.37 | 2.56 / 3.31 | 2.36 / 3.20 | 500 |
| `analyze_playlist` | 0.26 / 0.59 | 0.17 / 0.33 | 0.37 / 0.71 | 0.27 / 0.67 | 100 |

420 successful invocations in each displayed run, 30 samples per cache condition per tool. All 28 displayed recorded groups met provisional targets. The fresh Windows run has 420/420 successes, zero skips and 28,080 simulated credits; the earlier Windows run also had 420/420 successes. These are distinct historical and current runs, not a controlled before/after speed comparison. The two PNG graphs depict the historical Linux run, not the fresh Windows run. Linux Python 3.13.5 (5 visible logical CPUs); Windows Python 3.12.10 (12 logical CPUs). Hardware and interpreter differences prevent attribution to OS alone. Recorded credit savings: 930 → 6 per suite (99.35%). These are simulated independent runs, not one daily live budget.

## Live pilot (seconds; one observation per state)

| Tool | Cold | Warm | Cold / warm local credits | Warm hits | Provisional target (s) |
|---|---:|---:|---:|---:|---:|
| `get_video_details` | 0.191 | 0.013 | 1 / 0 | 1 | 3 |
| `find_similar_videos` | 1.566 | 0.473 | 204 / 1 | 4 | 15 |
| `find_similar_channels` | 18.333 | 10.198 | 248 / 23 | 27 | 60 |
| `recommend_videos` | 6.274 | 4.231 | 120 / 14 | 7 | 30 |
| `analyze_engagement` | 3.703 | 3.310 | 16 / 11 | 5 | 20 |
| `plan_playlist` | 1.082 | 0.044 | 201 / 0 | 3 | 20 |

All 12 live invocations succeeded with no skips; observed latency 31.149 s cold versus 18.269 s warm (summed independent invocations; 41.35% lower). Local credits 790 → 49 (93.80% lower), total 839, 47 cache hits. No writes; both proposals feasible. One sample per tool/state cannot establish p95. All timings exclude startup, stdio and client inference. Live playlist analysis and creation latency not measured. Local credits are not Google Cloud quota units.

## Ranking and concurrency

Recorded ranking: 3/3 returned relevant but 3/30 requested slots (10% P@5); negative-only cases correctly abstained; FR-1 retrieved only 1 of 24 labeled positive pairs across its two positive seeds. Historical live: 13/14 returned relevant (92.9%); 13/15 requested slots (86.7% P@5). These are distinct datasets and AI-assisted labels, not independent gold judgments. Live recall is unknown. Two mock sessions on both OSes: 40 requests, 22 charges, 18 cache hits, no outstanding reservations, cross-namespace proposal access denied; reservation race admitted 1 of 2 competing requests. This does not establish real multi-account deployment.

## Historical regression and evidence boundary

Linux Phase 6: 219 collected/passed (75 legacy, 144 canonical). Windows: 219 collected, 218 passed, one POSIX-only skip. All five local checks, 40-note Brain, five skills and scanner passed in user-reported output. Phase 5 live product workflow: 3 videos, 1737 seconds, 3 channels, 507 local credits, independent approval user-attested; actual private playlist screenshot exists but is excluded from publication. Attached skill invalid-ID test returned INVALID_INPUT, field video, zero credits and stopped. Brain-query was grounded in attached notes. Native automatic skill discovery remains unverified.

## Current Task 4b verification

On the Task 4b branch, pytest returned 261 passed, 1 skipped and 68 subtests passed (10.41 seconds); scanner reported zero violations. The restored Stage 3 regression suite remains included. Both historical PNG files matched their reference archive hashes. Fresh ranking results equal the archived ranking outputs; the historical-live portion is rescoring stored outputs, not fresh retrieval.

## Open acceptance decisions

Team must approve response-time targets, independently review relevance labels and agree local single-user scope or implement real multi-user support. Task 4b PR #45 was reviewed and approved by `anishnagubandi` and merged at commit `1b9d29d`; incomplete independent public metadata verification, independent human label review, and broader live validation remain open. Broader live sampling and live tail estimates are not available. No CI or reviewed PR is inferred from local tests. See `docs/phase6_evaluation_report.md` for historical method and `docs/traceability.md` for the current status.

## Task 4b relevance-label assessment

AI-assisted review examined 48 synthetic candidate-pair labels and 14 historical returned-result labels. No changes are recommended under the existing topical relevance criteria. Matrix algebra and eigenvalue drills are indirect prerequisites to quantum mechanics but may be excluded under a strict topical criterion; quantum error correction is a broader match for linear algebra for quantum computing. The freeCodeCamp result for 3Blue1Brown has partial overlap but primarily broader programming content. Learn with Maktum is a broad computer-science match for freeCodeCamp, not necessarily a practical programming match. These borderline judgments are retained and disclosed rather than relabeled after scoring.

Some historical public metadata could not be independently retrieved. Stored titles and upload examples provide partial evidence only. The original labels and ranking scores are unchanged. Independent human confirmation remains pending; AI-assisted review is not human gold-label validation. Historical live recall and generalization remain unknown. No new live API call was made in Task 4b.
