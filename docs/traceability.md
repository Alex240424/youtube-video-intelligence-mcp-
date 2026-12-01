# Requirements Traceability & Release Readiness Matrix ? v1.3.1

**Updated:** 1 December 2026 (Task 4c, Issue #46, PR #47 on branch `docs/task4c-traceability-and-review`)  
**Verified Base Commit:** `1b9d29d` (PR #45 merged)  
**Authoritative Source:** `docs/Software_Requirements_Specification.pdf` (v0.2, 9 November 2026) and companion `docs/srs.md`.

This matrix and its machine-readable companion `docs/traceability.csv` reconcile functional requirements (`FR-0`?`FR-5`), agent skills (`SK-1`?`SK-3`), non-functional/test requirements (`NFR-*`, `TR-*`), and engineering open issues (`OPEN-1`?`OPEN-12`) against verified repository code, tests, scripts, issues, and pull requests. Unsupported mappings remain marked `Pending`. This document does not amend the SRS or claim final instructor sign-off.

---

## 1. Scope, Branch Reconciliation & Excluded Task 4c Reference Artifacts

- **Branch & Issue Reconciliation:** Task 4c is tracked under Issue **#46** and **PR #47** on branch `docs/task4c-traceability-and-review` (branched from merged `main` at `1b9d29d`). No duplicate issue or PR was created.
- **23 Absent Task 4c Reference Candidate Files (Team-Documented Exclusion):** An external Task 4c reference bundle listed 26 candidate files, of which **23 files are absent from both `main` (`1b9d29d`) and PR #47** (they were not present in the repository checkout or reviewed PRs). Rather than fabricating or silently importing unreviewed files, Task 4c integrates only verified repository artifacts (`docs/traceability.md`, `docs/traceability.csv`, `brain/index.md`, `brain/projects/youtube-video-intelligence-mcp.md`, and `brain/log.md`) and leaves any unintegrated external reference documents excluded unless explicitly submitted and reviewed in a dedicated team PR.
- **Historical Evidence Boundary:** Historical Linux benchmarks (`evaluation/recorded_benchmark.json`, `evaluation/recorded_credits.png`, `evaluation/recorded_latency.png`), historical live ranking outputs (`evaluation/historical_live_ranking_labels.json`), and historical pilot timings in `docs/evaluation_summary.md` are preserved strictly as **historical/pilot evidence**. They must not be cited as fresh live production p95 measurements, and no private account identifiers, tokens, or raw personal payloads are tracked in this repository.

---

## 2. Functional Requirements Traceability (`FR-0`?`FR-5`)

*(Synchronized with `docs/traceability.csv`.)*

| Requirement | Summary | Issues / PRs | Canonical Implementation (`src/yt_mcp/`) | Automated Verification (`tests/`, `scripts/`) | Status & Boundaries |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-0** | Common JSON-RPC MCP server behavior, strict input validation, structured error codes, untrusted metadata handling | `#21`, `#29`, `#37` / PR `#38`, PR `#43` | `server.py`, `tools/definitions.py`, `tools/registry.py`, `core/identifiers.py`, `models/untrusted.py` | `tests/test_yt_mcp_server.py`, `tests/test_validator.py`, `tests/test_tools.py`, `tests/test_security.py`, `tests/test_negative.py`, `scripts/local_check.py` | **Verified (Offline)** (`261 passed, 1 skipped, 68 subtests`). Local stdio transport only (`OPEN-3`). |
| **FR-1** | Similar-video discovery from seed metadata + bounded search with multi-signal TF-IDF scoring (`get_video_details`, `find_similar_videos`) | `#11`, `#25`, `#33`, `#44` / PR `#13`, PR `#38`, PR `#45` | `services/similar_videos.py`, `core/similarity.py`, `core/text.py` | `tests/test_similarity.py`, `tests/test_canonical_regressions.py`, `scripts/phase6_ranking.py`, `evaluation/ranking_results.json` | **Implemented; Acceptance Pending.** Execution verified; synthetic fixed-slot `P@5` is `10%` (`1/24` positive pairs across positive fixture seeds), below ADR-014's unmet historical `0.60` target (`OPEN-5`, `OPEN-12`). |
| **FR-2** | Similar-channel discovery via subject extraction, bounded upload sampling, and multi-signal ranking (`find_similar_channels`) | `#11`, `#25`, `#33`, `#44` / PR `#13`, PR `#38`, PR `#45` | `services/similar_channels.py`, `core/channel_subjects.py` | `tests/test_v121_channels.py`, `tests/test_v13_subjects.py`, `scripts/fr2_acceptance.py`, `scripts/phase6_ranking.py` | **Implemented; Acceptance Pending.** Execution verified (`2/2` synthetic, `8/9` historical live returned relevant); incomplete independent public metadata verification and broader live sampling remain open (`OPEN-12`). |
| **FR-3** | Recommendations from liked videos, subscribed channels, and playlists without watch history (`recommend_videos`) | `#25`, `#33` / PR `#38`, PR `#43` | `services/recommendation.py` | `tests/test_recommendation.py`, `tests/test_stage3_restored_regressions.py` | **Verified (Offline).** Watch history never accessed or claimed; cold-start minimum enforced; formal ranking acceptance pending (`OPEN-12`). |
| **FR-4** | Engagement analysis by category and UTC time buckets (`analyze_engagement`) | `#25`, `#33` / PR `#38` | `tools/definitions.py`, `core/duration.py` | `tests/test_engagement.py`, `tests/test_duration.py`, `tests/test_v12_regressions.py` | **Verified (Offline).** Subscriptions retain `N/A` category/duration metadata; ADR-005 ratification pending (`OPEN-6`). |
| **FR-5** | Constrained playlist planning, hash-bound proposal persistence, two-step explicit approval, and playlist analysis (`plan_playlist`, `create_playlist`, `analyze_playlist`) | `#27`, `#37`, `#39` / PR `#38`, PR `#43` | `services/planner.py`, `core/planner.py`, `services/proposal_store.py`, `services/persistent_proposals.py`, `services/playlist_analysis.py`, `approval.py` | `tests/test_playlist_planner.py`, `tests/test_proposals.py`, `tests/test_phase4_compliance.py`, `tests/test_stage3_restored_regressions.py`, `tests/test_task3f_review_fixes.py`, `scripts/phase5_verify.py`, `scripts/forget_reconciled_proposal.py` | **Verified (Offline & Phase 5 Workflow).** Failed/ambiguous writes retain/reconcile persistent claims safely; zero live writes in CI; ADR-001/015 ratification pending (`OPEN-1`). |

---

## 3. Skills & Knowledge Traceability (`SK-1`?`SK-3`, `SB-1`?`SB-6`)

| Requirement | Issues / PRs | Artifact / Contract | Verification Evidence | Status & Boundaries |
| :--- | :--- | :--- | :--- | :--- |
| **SK-1** | `#27` / PR `#38` | `skills/video-to-playlist/SKILL.md`, MCP resource `skill://video-to-playlist` | `scripts/validate_skills.py`, `scripts/phase5_verify.py`, `tests/test_skill_evaluation.py` | **Verified (MCP Resource).** Automatic native client skill discovery remains unverified (`OPEN-9`). |
| **SK-2** | `#27`, `#39` / PR `#38` | `skills/local-check/SKILL.md`, MCP resource `skill://local-check`, `scripts/local_check.py` | `scripts/local_check.py` (`219` tests, `1` skipped, `5/5` steps), `scripts/validate_skills.py`, `.github/workflows/ci.yml` | **Verified (Local & PR CI).** |
| **SK-3** | `#27` / PR `#38` | `skills/brain-ingest/SKILL.md`, `skills/brain-query/SKILL.md`, `skills/brain-refine/SKILL.md` (`skill://brain-*`) | `scripts/validate_brain.py` (`45` notes, `0` broken links), `scripts/validate_skills.py` (`5` `SKILL.md` files), `scripts/phase5_refine_scratch.py` | **Verified (Offline).** |

---

## 4. Non-Functional, Security & Evaluation Gates (`NFR-*`, `TR-*`)

| Requirement | Issues / PRs | Mechanism | Evidence | Status & Remaining Work |
| :--- | :--- | :--- | :--- | :--- |
| **NFR-SEC** | `#15`, `#31`, `#42` / PR `#38`, PR `#43` | `auth/token_store.py`, `auth/refresh.py`, `auth/scope_manager.py`, `models/untrusted.py`, `approval.py`, `scripts/secret_scanner.py` | `tests/test_auth.py`, `tests/test_security.py`, `tests/test_stage3_restored_regressions.py`, `scripts/secret_scanner.py` (`0` violations) | **Verified (Offline).** Tokens kept outside repository; ADR-016 ratification pending. |
| **NFR-QUOTA** | `#15`, `#31`, `#42` / PR `#38`, PR `#43` | `services/quota_guard.py`, `services/persistent_quota.py`, `providers/cache.py`, `config.toml` | `tests/test_quota_guard.py`, `tests/test_cache.py`, `tests/test_stage3_restored_regressions.py` | **Verified (Offline).** Local credits (`1/100/50`) remain distinct from Google Cloud quota; private live responses uncached (`OPEN-7`, `OPEN-8`). |
| **NFR-REL / AVAIL** | `#39`, `#42` / PR `#38`, PR `#43` | Bounded retries, `ReadTimeout` handling, circuit breaker, write-claim recovery | `tests/test_live_repair_regressions.py`, `tests/test_phase6_evaluation.py`, `evaluation/reliability_checks.txt` (`8` passed, `6` subtests) | **Verified (Mocked HTTP).** No live fault injection performed. |
| **NFR-PERF / TR-5** | `#44` / PR `#45` | Paired cold/warm benchmark harness (`scripts/phase6_benchmark.py`) | `evaluation/phase6_windows_recorded.json` (`420/420` calls, `14/14` groups under provisional p95), historical `evaluation/recorded_benchmark.json`, `docs/evaluation_summary.md` | **Pending Team Target Agreement.** Provisional targets met offline; historical live pilot (`12` calls) does not establish tail p95 (`OPEN-10`). |
| **NFR-SCAL / TR-6** | `#42` / PR `#43` | Mock multi-session isolation & SQLite quota race (`scripts/phase6_concurrency.py`) | `evaluation/concurrency.json`, `evaluation/phase6_windows_concurrency.json`, `tests/test_phase6_evaluation.py` (`40` requests, `22` credits, `18` cache hits, `1/2` admitted in race) | **Partial (Mock Sessions Only).** Production stdio server uses a single local OAuth session (`OPEN-3`). |
| **NFR-ACC / TR-7** | `#44` / PR `#45` | Offline ranking metric evaluation (`scripts/phase6_ranking.py`) | `evaluation/fixture_ranking_labels.json` (`3/30` slots; `3/3` returned), `evaluation/historical_live_ranking_labels.json` (`13/15` slots; `13/14` returned), `evaluation/phase6_windows_ranking.json`, PR `#45` review (`PRR_kwDOV6UYU88AAAABbSjjMA`) | **Pending Formal Acceptance.** Execution verified and Task 4b approved by `anishnagubandi` on PR `#45` (`1b9d29d`); synthetic fixed-slot `P@5` remains `10%` (below ADR-014's unmet historical `0.60` target), and incomplete independent public metadata verification plus broader live validation remain open (`OPEN-12`). |
| **NFR-COMPAT** | `#8`, `#21`, `#39` / PR `#38` | Stdio JSON-RPC (`2024-11-05`), `RecordedProvider` CI + manual-only `live-api.yml` | `.github/workflows/ci.yml`, `.github/workflows/live-api.yml`, `tests/test_yt_mcp_server.py` | **Verified (Offline).** Native MCP skill auto-discovery and final client demo setup remain pending (`OPEN-9`, `OPEN-11`). |

---

## 5. Open Engineering Issues (`OPEN-1`?`OPEN-12`) Disposition

| Issue | Current Disposition | Remaining Action Before Final Release |
| :--- | :--- | :--- |
| **OPEN-1** | Implemented (`?10%` duration tolerance, exact-second bounds, inclusive max length) and verified in `test_duration.py` & `test_playlist_planner.py`. | Formal team ratification of ADR-001 / `docs/srs.md`. |
| **OPEN-2** | Implemented (Python 3.12+, Pydantic, JSON Schema, HTTPX, SQLite, Ruff + Pytest CI in `.github/workflows/ci.yml`). | Confirmed operational in PR CI (`validate-and-test`). |
| **OPEN-3** | Local stdio JSON-RPC with external OAuth storage implemented; mock concurrency verified in PR `#43`. | Confirm single-authorized-user local deployment scope with course staff. |
| **OPEN-4** | All 9 canonical tools implemented and schema-validated in `src/yt_mcp/tools/definitions.py` & `registry.py`. | Team sign-off on final schema freeze. |
| **OPEN-5** | `max_results` default `10`, inclusive bounds `1..25` enforced across discovery/recommendation tools. | Team ratification of ADR-014. |
| **OPEN-6** | Category IDs, UTC week/month/year buckets, and `N/A` subscription metadata implemented in `tools/definitions.py`. | Team ratification of ADR-005. |
| **OPEN-7** | `PersistentQuotaGuard` (SQLite, `America/Los_Angeles` reset, `BEGIN IMMEDIATE`) and `QuotaGuard` implemented and tested. | Ratify ADR-016; keep local credits distinct from Google Cloud quota. |
| **OPEN-8** | `MemoryCache` (`24h` public, `6h` search, `15m` private parameter; no caching of private live responses) implemented and tested. | Ratify ADR-016. |
| **OPEN-9** | 5 canonical `SKILL.md` files and `skill://<name>` MCP resources verified by `validate_skills.py` and `phase5_verify.py`. | Document manual skill attachment fallback where native client discovery is unverified. |
| **OPEN-10** | Fresh Windows (`420/420`) and historical Linux (`420/420`) recorded benchmarks + 12-call historical live pilot documented in `docs/evaluation_summary.md`. | Ratify provisional p95 thresholds in `evaluation/performance_targets.json`. |
| **OPEN-11** | MCP protocol `2024-11-05` stdio server verified in automated tests and prior Claude Desktop checks. | Confirm final client demonstration setup. |
| **OPEN-12** | Fixed-slot `P@5`, returned precision, coverage, and abstention metrics verified and approved in PR `#45` (`1b9d29d`); synthetic fixed-slot `P@5` is `10%` (below ADR-014's `0.60` historical target). | Complete broader live validation, resolve incomplete public metadata verification, and obtain formal ranking acceptance. |

---

## 6. Release Readiness & Pending Gates

- [x] Canonical runtime (`yt_mcp`) separated from legacy compatibility package (`youtube_mcp`) (`docs/implementation-boundaries.md`).
- [x] Offline PR CI (`validate-and-test`) active with `ruff`, `secret_scanner.py`, `validate_skills.py`, `validate_brain.py`, `local_check.py`, `pytest`, `phase5_verify.py`, and `phase5_refine_scratch.py`.
- [x] Manual-only live workflow (`.github/workflows/live-api.yml`) isolated from default PR CI (`0` live credentials/quota in PR runs).
- [x] Stage 3 regression suite restored (`261` passed, `1` skipped, `68` subtests passed) and Task 4a/4b evaluation evidence merged (`PR #43`, `PR #45` at `1b9d29d` with `anishnagubandi` approval).
- [ ] Team ratification of proposed ADRs (`013`?`018`) and open items (`OPEN-1`?`OPEN-12`).
- [ ] Formal ranking acceptance and broader live validation (`OPEN-12`).
- [ ] Final live demonstration walkthrough with agreed MCP client (`OPEN-11`).
