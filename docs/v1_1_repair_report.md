# v1.1.0 repair and verification report

## Baseline and scope
The current ZIP from the Windows project was used as the source. Its export excluded the required `src/yt_mcp/auth/token_store.py` by matching `token_` in the name. That **source module**, not a credential file, was restored from the preceding `YouTube_MCP_Updated.zip` before edits. Empty PARA directories are retained. The four original requirement/design PDFs, source packages, skills, brain, scripts, tests and CI workflows are preserved. The two playlist HTTP corrections verified by the user remain in `providers/live.py`.

The following changes address the user's actual live and Claude recorded-mode findings. The SRS's FR-1/2 metadata similarity, FR-3 profile sources/no watch history, FR-4.5 period comparison, FR-5.6 constraint reporting, FR-5.8/9 confirmation, FR-5.10 quota/write protection, IF-9 paging, IF-10–12 authorization, and NFR-QUO/SEC/REL requirements guided the repair. Exact-second selection, a 60-second minimum, topical score floors, local persistence and optional desktop approval are implementation decisions, not new requirements falsely attributed to the supplied SRS.

## Changes and evidence
All tests in the additional file `tests/test_live_repair_regressions.py` run without network or account credentials. The named older tests include both legacy and canonical code, so the total is not a count of exclusively canonical tests.

| Area | Repair | Test evidence / remaining validation |
|---|---|---|
| FR-1 | Zero overlap no longer renormalizes away the text weight; unknown languages don't count as matches; weak positive signals are included in reasons. Configurable text floor; query fallback without tags; search results retained before upload-only candidates. | `RankingTests`; live neural-network ranking needs empirical retest. |
| FR-2 | Use meaningful topic labels, profile text and sampled uploads, not a raw generic Wikipedia URL; discover via channel and video search; bounded candidate upload sampling; topical floor. Recorded exact known fixture IDs and official URLs accepted only for recorded provider. | `RankingTests`; 3Blue1Brown live ranking needs retest. |
| FR-3 | Include every positive text contribution, avoid preference credit for unknown duration, clarify distinct preference-item counts, bounded paging and coverage. Rich synthetic fixture allows successful recommendations without lowering minimum. | `RankingTests`; base cold-start case retained. |
| FR-4 | Both period summaries, full distribution comparisons and category share deltas; null unavailable duration comparisons; distinguish subscriptions, video entries and missing/unavailable metadata; no invented live timestamps. | `AnalyticsTests`; live comparison needs rerun. |
| FR-5 | Preserve correct query parameters for both POST endpoints. Apply configured relevance threshold and min duration, exact-second selection with time-weighted relevance, explicit language uncertainty and privacy in proposals; nominal estimated write cost includes one channel lookup. | `PlannerTests`, `LiveHttpTests`; no actual writes made during this repair. |
| Playlist analysis | Preserve duplicate playlist entries and unavailable video counts rather than silently dropping them; report truncation. | Existing playlist tests and user live baseline; updated live retest pending. |
| Provider | Bounded likes, subscriptions, own playlists and playlist-item paging; channel batches; page-limit reporting; sanitize upstream errors; nonretryable 400/403; public upload reads prefer API key. | `LiveHttpTests`; no real API calls. |
| OAuth | Restore token storage; hide tokens in repr; atomic local token file update, official fixed-endpoint refresh with explicit reauthorization fallback and authorization-session namespace; no full auth URL in normal CLI output. | `AuthAndApprovalTests`; live refresh and Windows secret storage behavior require local verification. |
| Quota | SQLite local ledger persists attempted charges before HTTP and uses transactional workflow reservations across processes. Fail closed for abandoned reservations; Pacific reset. | `PersistentStateTests`; no historical/external usage import. Cache remains session-local. |
| Confirmation | Independent local terminal, optional Tk desktop dialog with exact phrase, denial on no GUI/timeout/close; updated skill schema and instructions. | `AuthAndApprovalTests`, existing unapproved-write checks. Actual GUI/Claude workflow pending. |
| Idempotency | Durable per-authorization-session proposal receipts; atomic write claim; repeated valid completed proposal returns receipt; wrong hash rejected; uncertain writes blocked from blind retry. | `PersistentStateTests`; no cross-account/re-authorized-session claim. |
| Execution | Graceful Ctrl+C; version 1.1.0; updated execution guide and video-to-playlist skill. | Local-check and demo. |

## Executed verification
- `python -m unittest discover tests -v` — **126 tests, OK** (94 previous tests + 32 new regression tests).
- `python scripts/local_check.py` — **5/5 PASS** including actual stdio subprocess, fixture tool call, syntax and full tests.
- `python scripts/demo.py` — canonical offline demonstration passed, including independent-approval refusal and fixture-only approval.
- `python scripts/validate_brain.py` — 28 notes, 0 broken links.
- `python scripts/validate_skills.py` — 5 skill files validated.
- `python scripts/secret_scanner.py` — 0 violations under the repository scanner's supported patterns. This scanner is not a proof that all possible secrets are absent.

## Known limitations and acceptance gates
1. No live YouTube/Google OAuth requests, Claude Desktop operation, or Windows GUI interaction were performed for this updated release. The user's earlier successful live session used the preceding version. Retest live read operations and explicit private playlist creation on the actual machine.
2. Improved relevance is algorithmically and synthetically tested, not a measured guarantee of ranking precision/recall. Language is inferred from API metadata plus explicit title-conflict heuristics, not spoken content analysis. Exact-second planner still cannot guarantee a coherent curriculum and may report a shortfall. Minimum duration policy and metadata-based filters are adjustable.
3. Local quota starts at new version's first recorded HTTP attempt; external tools/direct API calls and previous-version charges aren't imported. Abandoned reservations hold unused budget until reset; cache counts remain session-local. Google quota is authoritative. The configured 100/50/1 costs were preserved from the existing project; revalidate against Google's current documentation for final acceptance.
4. State is local and single-user. Reauthorization creates a fresh proposal namespace. Ambiguous POST outcomes deliberately require manual reconciliation; no promise of exactly-once remote mutations after network loss. Native popup is not secure against an AI with control of the user's OS/input, so keep approval independently human-operated.
5. Bounded paging is not full-library acquisition for accounts larger than configured limits. The recommendation engine excludes known videos in the retrieved sample, not all unseen library history.
6. The original legacy package/tests and historical SRS/SDD/ADR documents remain; all legacy test cases have not been migrated. Final ranking benchmark, performance acceptance, full requirements traceability audit, CI execution on GitHub, actual team contribution history, and end-to-end skill acceptance remain to be verified.
