# Requirements Traceability & Release Readiness Matrix ? v1.3.1

**Updated:** 1 December 2026 (Task 4c, Issue #46)  
**Verified Base Commit:** `1b9d29d` (PR #45 merged)  
**Authoritative Source:** `docs/Software_Requirements_Specification.pdf` (v0.2, 9 November 2026) and companion `docs/srs.md`.

This document reconciles functional requirements (`FR-0`?`FR-5`), agent skills (`SK-1`?`SK-3`), non-functional/test requirements (`NFR-*`, `TR-*`), and engineering open issues (`OPEN-1`?`OPEN-12`) against integrated code, tests, scripts, and evaluation artifacts. It does not amend the SRS or claim instructor sign-off.

---

## 1. Functional Requirements Traceability (`FR-0`?`FR-5`)

| Requirement | Summary | Canonical Implementation (`src/yt_mcp/`) | Automated Verification (`tests/`, `scripts/`) | Status & Boundaries |
| :--- | :--- | :--- | :--- | :--- |
| **FR-0** | Common JSON-RPC MCP server behavior, strict input validation, structured error codes, untrusted metadata handling | `server.py`, `tools/definitions.py`, `tools/registry.py`, `core/identifiers.py`, `models/untrusted.py` | `tests/test_yt_mcp_server.py`, `tests/test_validator.py`, `tests/test_tools.py`, `tests/test_security.py`, `tests/test_negative.py`, `scripts/local_check.py` | **Implemented & verified offline** (`261 passed, 1 skipped, 68 subtests`). |
| **FR-1** | Similar-video discovery from seed metadata + bounded search with multi-signal TF-IDF scoring (`get_video_details`, `find_similar_videos`) | `services/similar_videos.py`, `core/similarity.py`, `core/text.py` | `tests/test_similarity.py`, `tests/test_canonical_regressions.py`, `scripts/phase6_ranking.py`, `evaluation/ranking_results.json` | **Implemented; sparse fixture coverage disclosed** (`1/24` positive pairs across positive fixture seeds; `5/5` on 1 historical live seed). |
| **FR-2** | Similar-channel discovery via subject extraction, bounded upload sampling, and multi-signal ranking (`find_similar_channels`) | `services/similar_channels.py`, `core/channel_subjects.py` | `tests/test_v121_channels.py`, `tests/test_v13_subjects.py`, `scripts/fr2_acceptance.py`, `scripts/phase6_ranking.py` | **Implemented; offline verified** (`2/2` returned relevant on synthetic channels; `8/9` returned relevant on 2 historical live channel seeds). |
| **FR-3** | Recommendations from liked videos, subscribed channels, and playlists without watch history (`recommend_videos`) | `services/recommendation.py` | `tests/test_recommendation.py`, `tests/test_stage3_restored_regressions.py` | **Implemented; offline verified.** Watch history never accessed or claimed; cold-start minimum enforced. |
| **FR-4** | Engagement analysis by category and UTC time buckets (`analyze_engagement`) | `services/engagement.py`, `core/duration.py` | `tests/test_engagement.py`, `tests/test_duration.py`, `tests/test_v12_regressions.py` | **Implemented; offline verified.** Subscriptions retain `N/A` category/duration metadata per `OPEN-6`. |
| **FR-5** | Constrained playlist planning, hash-bound proposal persistence, two-step explicit approval, and playlist analysis (`plan_playlist`, `create_playlist`, `analyze_playlist`) | `services/planner.py`, `core/planner.py`, `services/proposal_store.py`, `services/persistent_proposals.py`, `services/playlist_analysis.py`, `approval.py` | `tests/test_playlist_planner.py`, `tests/test_proposals.py`, `tests/test_phase4_compliance.py`, `tests/test_stage3_restored_regressions.py`, `tests/test_task3f_review_fixes.py`, `scripts/phase5_verify.py`, `scripts/forget_reconciled_proposal.py` | **Implemented; offline & Phase 5 workflow verified.** Failed/ambiguous writes retain/reconcile persistent claims safely; zero live writes in CI. |

---

## 2. Skills & Knowledge Traceability (`SK-1`?`SK-3`, `SB-1`?`SB-6`)

| Requirement | Artifact / Contract | Verification Evidence | Status & Boundaries |
| :--- | :--- | :--- | :--- |
| **SK-1** | `skills/video-to-playlist/SKILL.md`, MCP resource `skill://video-to-playlist` | `scripts/validate_skills.py`, `scripts/phase5_verify.py`, `tests/test_skill_evaluation.py` | **Implemented & verified via MCP resources.** Automatic native client skill discovery remains unverified (`OPEN-9`). |
| **SK-2** | `skills/local-check/SKILL.md`, MCP resource `skill://local-check`, `scripts/local_check.py` | `scripts/local_check.py` (5/5 steps, 219 unittest cases), `scripts/validate_skills.py`, `.github/workflows/ci.yml` | **Implemented & verified in local and remote PR CI.** |
| **SK-3** | `skills/brain-ingest/SKILL.md`, `skills/brain-query/SKILL.md`, `skills/brain-refine/SKILL.md` (`skill://brain-*`) | `scripts/validate_brain.py` (`45 notes, 0 broken links`), `scripts/validate_skills.py` (`5 SKILL.md files`), `scripts/phase5_refine_scratch.py` | **Implemented & verified offline.** |

---

## 3. Non-Functional, Security & Evaluation Gates (`NFR-*`, `TR-*`)

| Requirement | Mechanism | Evidence | Status & Remaining Work |
| :--- | :--- | :--- | :--- |
| **NFR-SEC-1..5** (Secrets, OAuth, untrusted text, write safety) | `auth/token_store.py`, `auth/refresh.py`, `auth/scope_manager.py`, `models/untrusted.py`, `approval.py`, `scripts/secret_scanner.py` | `tests/test_auth.py`, `tests/test_security.py`, `tests/test_stage3_restored_regressions.py`, `scripts/secret_scanner.py` (`0 violations`) | **Verified offline.** Scanner covers configured patterns/file types; tokens kept outside repository. |
| **NFR-QUOTA / Cache** | `services/quota_guard.py`, `services/persistent_quota.py`, `providers/cache.py`, `config.toml` | `tests/test_quota_guard.py`, `tests/test_cache.py`, `tests/test_stage3_restored_regressions.py` | **Verified offline.** Local credits (`1/100/50`) remain distinct from Google API quota (`OPEN-7`); private live responses uncached (`OPEN-8`). |
| **NFR-REL / NFR-AVAIL** | Bounded retries, `ReadTimeout` handling, circuit breaker, write-claim recovery | `tests/test_live_repair_regressions.py`, `tests/test_phase6_evaluation.py`, `evaluation/reliability_checks.txt` (`8 passed, 6 subtests`) | **Verified via mocked HTTP.** No live fault injection performed. |
| **NFR-PERF-1/2, TR-5** | Paired cold/warm benchmark harness (`scripts/phase6_benchmark.py`) | `evaluation/phase6_windows_recorded.json` (`420/420` calls, `14/14` groups under provisional p95), historical `evaluation/recorded_benchmark.json`, `docs/evaluation_summary.md` | **Provisional targets met offline;** formal team target sign-off and broader live p95 remain open (`OPEN-10`). |
| **NFR-SCAL-1/2, TR-6** | Mock multi-session isolation & SQLite quota race (`scripts/phase6_concurrency.py`) | `evaluation/concurrency.json`, `evaluation/phase6_windows_concurrency.json`, `tests/test_phase6_evaluation.py` (`40` requests, `22` charges, `18` cache hits, `1/2` admitted in race) | **Partial (mock sessions only).** Production stdio server uses single local OAuth session (`OPEN-3`). |
| **NFR-ACC-1/2, TR-7** | Offline ranking evaluation (`scripts/phase6_ranking.py`) | `evaluation/fixture_ranking_labels.json` (`3/30` slots; `3/3` returned), `evaluation/historical_live_ranking_labels.json` (`13/15` slots; `13/14` returned), PR #45 independent review | **Verified offline;** broader real-world sampling and gold-label expansion remain open (`OPEN-12`). |
| **NFR-COMPAT** | Stdio JSON-RPC (`2024-11-05`), `RecordedProvider` CI + opt-in manual `live-api.yml` | `.github/workflows/ci.yml`, `.github/workflows/live-api.yml`, `tests/test_yt_mcp_server.py` | **Verified offline.** Native MCP skill auto-discovery unverified (`OPEN-9`, `OPEN-11`). |

---

## 4. Open Engineering Issues (`OPEN-1`?`OPEN-12`) Disposition

| Issue | Current Disposition | Remaining Action Before Final Release |
| :--- | :--- | :--- |
| **OPEN-1** | Implemented (`?10%` duration tolerance, exact-second bounds, inclusive max length) and covered by `test_duration.py` & `test_playlist_planner.py`. | Formal team ratification of ADR-001 / `docs/srs.md`. |
| **OPEN-2** | Implemented (Python 3.12+, Pydantic, JSON Schema, HTTPX, SQLite, Ruff + Pytest CI in `.github/workflows/ci.yml`). | Confirmed operational in PR CI (`validate-and-test`). |
| **OPEN-3** | Local stdio JSON-RPC with external OAuth storage implemented; mock concurrency verified in PR #43. | Confirm single-authorized-user local deployment scope with course staff. |
| **OPEN-4** | All 9 canonical tools implemented and schema-validated in `src/yt_mcp/tools/`. | Team sign-off on final schema freeze. |
| **OPEN-5** | `max_results` default `10`, inclusive bounds `1..25` enforced across discovery/recommendation tools. | Team ratification of ADR-014. |
| **OPEN-6** | Category IDs, UTC week/month/year buckets, and `N/A` subscription metadata implemented in `services/engagement.py`. | Team ratification of ADR-005. |
| **OPEN-7** | `PersistentQuotaGuard` (SQLite, `America/Los_Angeles` reset, `BEGIN IMMEDIATE`) and `QuotaGuard` implemented and tested. | Ratify ADR-016; keep local credits distinct from Google Cloud quota. |
| **OPEN-8** | `MemoryCache` (`24h` public, `6h` search, `15m` private parameter; no caching of private live responses) implemented and tested. | Ratify ADR-016. |
| **OPEN-9** | 5 canonical `SKILL.md` files and `skill://<name>` MCP resources verified by `validate_skills.py` and `phase5_verify.py`. | Document manual skill attachment fallback where native client discovery is unverified. |
| **OPEN-10** | Fresh Windows (`420/420`) and historical Linux (`420/420`) recorded benchmarks + 12-call live pilot documented in `docs/evaluation_summary.md`. | Ratify provisional p95 thresholds in `evaluation/performance_targets.json`. |
| **OPEN-11** | MCP protocol `2024-11-05` stdio server verified in automated tests and prior Claude Desktop checks. | Confirm final client demonstration setup. |
| **OPEN-12** | Fixed-slot `P@5`, returned precision, coverage, and abstention metrics verified in PR #45; AI-assisted labels reviewed in PR #45. | Optional broader human-annotated live sample if permitted by quota. |

---

## 5. Final Release Readiness Checklist

- [x] Canonical runtime (`yt_mcp`) separated from legacy compatibility package (`youtube_mcp`) (`docs/implementation-boundaries.md`).
- [x] Offline PR CI (`validate-and-test`) active with `ruff`, `secret_scanner.py`, `validate_skills.py`, `validate_brain.py`, `local_check.py`, `pytest`, `phase5_verify.py`, and `phase5_refine_scratch.py`.
- [x] Manual-only live workflow (`.github/workflows/live-api.yml`) isolated from default PR CI (`0` live credentials/quota in PR runs).
- [x] Stage 3 regression suite restored (`261 passed, 1 skipped, 68 subtests passed`) and Task 4a/4b evaluation evidence merged (`PR #43`, `PR #45` / `1b9d29d`).
- [ ] Team ratification of proposed ADRs (`013`?`018`) and open items (`OPEN-1`?`OPEN-12`).
- [ ] Final live demonstration recording / walkthrough with agreed MCP client.
