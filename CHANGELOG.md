# Changelog

## [Unreleased] - Submission audit (2026-12-04)

- Schedule a separate quota-bounded weekly public metadata health check; keep manual dispatch.
- Reject malformed fixture channel URLs and unsupported provider modes.
- Run the full offline pytest suite in local-check; extend secret scanning to GitHub token patterns and directory symlinks.
- Record new regression evidence and outstanding acceptance gates in `docs/submission_audit_2026-12-04.md`.
- No remote merge, reviewed PR, new release tag or live API run is asserted.

## [Unreleased] - Task 4d reviewer corrections (2026-12-02)

- Restored `python -m pytest -q` to the CI workflow while retaining the Phase 7 documentation check.
- Added four `analyze_playlist` invalid-identifier regression tests covering both identifiers supplied, neither supplied, and empty values for either identifier.
- Focused compliance verification: 46 passed, 1 skipped and 6 subtests passed in 4.24 seconds.
- Submitted Task 4d as PR #49; its GitHub check succeeded.
- Independent verification completed for commit `259131e255dde7d3b903b7d992e3f2a9a11c312a`; formal PR acceptance and merge remain pending.
- No new release version, release tag or production-readiness claim is made.

## [Unreleased] - Task 4d integration candidate (2026-12-01)

### Changed
- Align the canonical `analyze_playlist` tool schema with the documented API and registry validation, including non-empty playlist identifiers and exactly-one-of proposal or playlist input.
- Reconcile the requirement traceability documentation across 165 formal requirements and 12 open tracking records.
- Update integration review notes, ADR evidence, development planning, GitHub handoff and local verification records.

### Verification
- Local verification results are recorded in `docs/phase7_verification.txt`.
- Task 4d remains a review candidate. Independent review, its PR checks, outstanding acceptance decisions and release approval are pending.
- No new release version or release tag is claimed.


All notable changes to the **YouTube Video Intelligence MCP Server** project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), adhering to Semantic Versioning.

---

## [1.3.1] - 2026-11-27

- Validate nested periods, identifier and language formats, integer fields and candidate IDs before API work; identify offending fields.
- Enforce the SK-1.9 stop instruction, add canonical stdio and negative-path tests, and preserve independent approval and idempotence.
- Journal playlist write intent and distinguish confirmed additions, definite failures, unknown and unattempted items. Never retry an ambiguous POST.
- Prune expired unused plans and aged resolved receipts/ledger rows; preserve unresolved writes until explicit local reconciliation. Disable live caching of potentially private playlist entries and OAuth-only metadata.
- Enforce configured HTTP timeouts, retry scheduling window and circuit breaker; extend secret scanning and add Windows ACL screening.
- Preserve 169 existing tests, add 43 canonical tests, update canonical API reference and retain the revised SRS separately. See `docs/v1_3_1_phase4_report.md`.

## [1.3.0] - 2026-11-27

- Fix FR-2 discovery contamination observed in v1.2.1: title-supported subject vocabulary across multiple domains, generic/event/brand filtering, and lexical fallback for unrecognized subjects.
- Rank candidate search hits by topical evidence before independent sampling; blend lexical TF-IDF with independent title-subject overlap; require specific subject uploads when the seed has technical subjects.
- Report seed sampled titles, classified subject counts, matching upload examples, lexical and subject similarity separately. Add an opt-in compact stdio acceptance script.
- Preserve all 158 tests and add 11 regressions (169 total). See `docs/v1_3_release_report.md`. Real FR-2 acceptance remains pending.

## [1.2.1] - 2026-11-26

- Repair the remaining FR-2 live discovery failure: broaden the seed upload window, sample across the bounded window, diversify subject phrases, add up to two fallback queries, and prioritize candidate sampling across distinct query groups.
- Require independently sampled uploads for qualified channels; retain the configured overlap and text gates, combine whole-channel and topic-cluster TF-IDF cosine, and expose detailed seed/search/rejection evidence.
- Increase and explicitly reserve the bounded search/sample workflow cost (including retry allowance); preserve OAuth, persistent quota and receipts, and all write paths.
- Add ten FR-2 regressions (158 total); update one old two-search limit assertion for the new configurable bound. See `docs/v1_2_1_release_report.md`.

## [1.2.0] - 2026-11-26

- Require meaningful video title/tag overlap, filter promotional text and reduce structural ranking weights.
- Discover channels from subject-based video searches and compare sampled content profiles instead of brand names.
- Require explicit topic coverage for playlist selection; exclude study-roadmap filler unless requested and report shortfalls.
- Clarify idempotent receipt responses, preserve local state and migrate quota attempt classifications without guessing historical actions.
- Add safe OAuth expiry diagnostics, optional manual authorization link and timeout; test automatic refresh through authenticated provider requests.
- Correct exact-share comparison rounding and empty analytics output, document current Google quota reference separately from conservative application credits.
- Add 22 regression tests (148 total), preserve original requirements and v1.1 security workflow. See `docs/v1_2_release_report.md` for evidence and acceptance limits.

## [1.1.0] - 2026-11-26

- Consolidated live-test repairs in the canonical `yt_mcp` runtime; kept both successful playlist POST fixes.
- Fixed text-weight normalization and missing scoring explanations, improved topical channel/video discovery, fixture ID resolution, analytics coverage and category comparisons.
- Added bounded paging, metadata language conflict handling, configurable minimum video length, exact-second playlist selection, local OAuth refresh, persistent live quota and credential-session proposal receipts.
- Added optional independent native desktop approval and updated `video-to-playlist` skill for the actual tool schema.
- Added 32 targeted regression tests; 126 total tests passed offline. See `docs/v1_1_repair_report.md` for remaining live and acceptance gates.

## [1.0.0] - 2026-11-07

### Added
- **Core MCP Server (`src/youtube_mcp/server.py`):** JSON-RPC 2.0 server supporting standard I/O (stdio) and HTTP/SSE transports.
- **Provider Abstraction (`src/youtube_mcp/provider_interface.py`):**
  - `YouTubeProvider`: Live HTTPS integration with YouTube Data API v3, request batching (up to 50 IDs), and comprehensive domain error mapping (`QUOTA_EXCEEDED`, `YOUTUBE_SIGNUP_REQUIRED`, `RATE_LIMITED`, `NOT_FOUND_OR_PRIVATE`).
  - `RecordedProvider`: 100% offline fixture replayer for continuous integration and deterministic testing.
  - `FakeProvider`: Scriptable testing double supporting error injection and call tracking.
- **Similarity Engine (`src/youtube_mcp/similarity.py`):**
  - In-house TF-IDF vectorization and cosine similarity over video titles, descriptions, and tags.
  - Multi-signal weighted scoring combining text similarity, category matching, channel matching, duration proximity, and language compatibility.
  - Channel similarity ranking.
- **Duration Parser (`src/youtube_mcp/duration.py`):** ISO 8601 duration parser supporting days, hours, minutes, and seconds, with robust handling of live streams (`PT0S` -> None) and malformed values.
- **Playlist Planner (`src/youtube_mcp/playlist_planner.py`):**
  - Knapsack-like bounded selection solver respecting per-video runtime limits (`<= max_video_minutes`) and cumulative target runtime within 10% tolerance (`ADR-001`).
  - Shortfall detection and transparent auditing reports.
- **Two-Step Confirmation Gate (`src/youtube_mcp/proposal_store.py`):**
  - Server-side proposal store with SHA-256 content hashing and 15-minute TTL.
  - Complete defense against prompt injection in untrusted video metadata (`NFR-SEC-4`).
- **Engagement Analyzer (`src/youtube_mcp/engagement.py`):** Aggregates top channels, YouTube category distribution, weekly/monthly temporal trends, and video length histogram percentiles. Supports period-over-period delta comparisons.
- **Recommendation Service (`src/youtube_mcp/recommendation.py`):** Builds user taste profile centroid from liked videos and playlists without watch history (`CON-2`), excluding already-known content.
- **Quota Guard & Caching (`src/youtube_mcp/quota_guard.py`, `src/youtube_mcp/cache.py`):**
  - Pre-call quota estimation rejecting over-budget operations before any API call is made (`TQ-6`).
  - Thread-safe in-memory LRU cache with TTL expiration where cache hits cost 0 units (`NFR-QUO-3`).
- **Agent Skills:**
  - `skills/video-to-playlist/SKILL.md`: 5-step curation workflow with prompt injection safety and confirmation gate.
  - `skills/local-check/SKILL.md`: 5-step local verification protocol.
  - `skills/brain-ingest/SKILL.md`, `skills/brain-refine/SKILL.md`, `skills/brain-query/SKILL.md`: Second Brain maintenance skills.
- **Automated Test Suite (75 Tests):**
  - Unit tests (`TQ-1`), Integration tests (`TQ-2`), System E2E tests (`TQ-3`), Negative fault injection matrix (`TQ-4`), Quota tests (`TQ-6`), Skill evaluations (`TQ-7`), Security tests (`TQ-SEC`).
- **Tooling & CI Scripts:**
  - `scripts/local_check.py`: Runs 5-step local check.
  - `scripts/validate_skills.py`: Validates YAML frontmatter and formatting.
  - `scripts/validate_brain.py`: Validates PARA structure and wikilinks.
  - `scripts/secret_scanner.py`: Scans repository for credentials and personal data patterns.
  - `scripts/demo.py`: Live demonstration walkthrough script.
  - `.github/workflows/ci.yml` and `.github/workflows/live-api.yml`.
- **Obsidian Second Brain (`brain/`):** PARA structure with 24 notes, 12 distilled research references, and operation logs.
- **Architecture & Design:** ADR-001 through ADR-010 in `docs/adr/`, formal SRS (`docs/srs.md`), UML architecture diagrams (`docs/architecture.md`), data models (`docs/data_models.md`), and traceability matrix (`docs/traceability.md`).

## v1.3.1 Phase 5 knowledge and evaluation supplement (2026-11-27)
- No runtime version, production source, dependency or configuration change.
- Ten source-backed technical research notes ingested and refined, current-version clarifications, stage and AI session notes, full index and log.
- Brain skill instructions strengthened for sources, duplicate/link repair, grounded query and human review.
- Recorded-only skill verification, actual Brain workflow records and client demonstration guide. Live client evidence and reviewed PRs pending.

## v1.3.1 Phase 6 evaluation supplement (2026-11-27)
- 420 recorded latency/cache/quota observations, labeled ranking datasets, mock concurrency and reliability checks.
- Seven new canonical evaluation tests; production source and runtime version unchanged.
- Added provisional targets and opt-in quota-bounded live pilot. Real multi-user scope, team targets and independent review remain open.
- Recorded Phase 5 user-reported live skill evidence without personal playlist IDs.

## v1.3.1 - Phase 7 documentation candidate (2026-11-27)

- Consolidated recorded Linux and Windows performance and live pilot reports; preserved ranking and concurrency limitations.
- Reconciled canonical user/developer, architecture, data-model and requirements documentation; per-ID traceability draft, current ADR catalogue and genuine-review handoff.
- No runtime changes. No remote CI run, reviewed PR or release tag claimed. Team target, label and scope decisions pending.
- Full regression suite: 265 passed, 1 skipped and 68 subtests passed in 14.85 seconds.
- Local verification: all five local checks passed; Brain validation, skills validation and secret scanning passed.
