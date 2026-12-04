# Defect Log and Regression Tests

**Requirement Trace:** TQ-8, SDLC 5

This document tracks all significant defects discovered during development and testing, along with the corresponding root-cause analysis and automated regression tests added to prevent regressions.

| Defect ID | Date | Summary | Severity | Root Cause | Fix PR / Commit | Regression Test |
|---|---|---|---|---|---|---|
| **DEF-001** | 2026-11-07 | Synthetic video fixtures used 12-character ID strings (`synth_vid_01`) instead of 11 characters, causing `VALIDATION_ERROR`. | Medium | Validator strictly enforces YouTube 11-char ID standard (`VIDEO_ID_REGEX`), which rejected test fixtures with 12 characters. | Commit `fix: normalize synthetic video IDs` | `tests/test_system.py::test_st_fr1_find_similar_videos`, `tests/test_validator.py::test_parse_video_ref_valid` |
| **DEF-002** | 2026-11-07 | `ProposalStore.get_and_validate` rejected created proposals, preventing Step 5 `analyze_playlist` from analyzing a newly created playlist. | High | Proposal validation checked `proposal.status != "proposed"` unconditionally, blocking post-creation analytical inspection. | Commit `fix: allow created proposals in analysis` | `tests/test_skill_evaluation.py::test_scenario_1_normal_run` |
| **DEF-003** | 2026-11-07 | `NameError: name 'Counter' is not defined` inside `_handle_analyze_playlist`. | Medium | Missing import from `collections` in `tools.py`. | Commit `fix: import Counter in tools.py` | `tests/test_skill_evaluation.py::test_scenario_1_normal_run` |
| **DEF-004** | 2026-11-07 | `scripts/local_check.py` failed to import `scripts.secret_scanner` due to project root missing from `sys.path`. | Low | Only `src` was inserted into `sys.path`. | Commit `fix: add root dir to sys.path in local_check` | `scripts/local_check.py::main` |

## Phase 3 audit findings — v1.3.1 repair

The following records use audit IDs, not fabricated GitHub issue/PR numbers. All verification below is offline; actual review links remain pending. See `docs/v1_3_1_phase4_report.md` for exact test names and limitations.

| Audit ID | Defect | v1.3.1 action / status |
|---|---|---|
| AUD-01 | Invalid ID lacked offending field | Structured preflight field; canonical regression passes |
| AUD-02 | Malformed nested engagement periods accepted | Required bounds, reject extra properties/date errors; canonical regressions pass |
| AUD-03 | Invalid candidate IDs reached provider | Validate every candidate before provider; canonical regression passes |
| AUD-04 | Malformed language accepted | Syntax check and primary normalization; canonical regressions pass |
| AUD-05 | Failed skill allowed topic-only continuation | Explicit SK-1.9 stop; scripted regression passes; actual agent pending |
| AUD-06 | No bounded plan/ledger retention | Activity-based retention, private-cache restrictions and manual reconciliation cleanup; tests pass |
| AUD-07 | Retry timeouts and breaker ignored | Configured bounded scheduling and circuit breaker; mocked tests pass |
| AUD-08 | Ambiguous insertions counted as failures | Pre-write intent, explicit outcomes, durable receipts; tests pass |
| AUD-09 | Legacy API reference | Regenerated from actual canonical definitions |
| AUD-10 | Noisy FR-2 classification and candidate sampling | Documented quality limitation; no ranking redesign during Phase 4; Phase 6 evaluation pending |

## Phase 7 current regression ledger (no invented issue/PR IDs)

| Finding | Corrective evidence | Remaining |
|---|---|---|
| FR-1 promotional and weak text overlap (v1.2) | test_v12_regressions.py: no-tags, promotional, explanation and empty-result cases | Rich fixture low recall still open (TR-7) |
| FR-2 brand queries and empty results (v1.2.1) | test_v13_subjects.py; two live domain results in evaluation summary | Subject ambiguity and sampling limit; not a universal accuracy claim |
| FR-5 roadmap/relevance and exact-second constraints | test_v12_regressions.py; test_live_repair_regressions.py | Metadata quality limits |
| Refresh and persistent idempotency | test_live_repair_regressions.py; test_v12_regressions.py; live refresh user report | Unknown writes cannot be globally deduplicated across new proposals |
| AUD-01–04 validation | test_phase4_compliance.py ValidationTests; malformed seed live Claude result | No exhaustive fuzzing |
| AUD-05 strict skill stop | attached skill read and invalid-ID zero-credit stop; scripted zero-result branch | Native auto-discovery unverified |
| AUD-06–08 retention, retry and partial write | RetentionTests, ReliabilityTests, WriteReceiptTests | Live fault injection not performed |
| AUD-09 outdated docs | canonical API and Phase 7 reconciliation | Human doc review pending |
| AUD-10 ranking evaluation | phase6 ranking on Linux and Windows; historical live labels | Human review, broader sampling, sparse FR-1 retrieval |

All GitHub issue and reviewed PR references are pending actual repository inspection. Historical commit descriptions above are not independently verified SHA references.

## Stage 3 integration regression corrections

Discovered during independent Task 4a review on 2026-11-30.
The findings concern the integrated implementation preceding PR #43,
rather than changes introduced by that evaluation PR.

| ID | Regression | Severity | Corrective action |
|---|---|---|---|
| R01 | Stale OAuth refresh overwrites newer authorization | High | Cross-process locking and conditional persistence |
| R02 | Mutable reservation expands available budget | High | Independent internal reservation state |
| R03 | Commit exceeds reserved credits | High | Validate actual spend against reservation |
| R04 | OAuth scope helper inconsistency | Medium | Restore read/write scope hierarchy |
| R05 | Invalid recorded playlist insertion accepted | Medium | Validate simulated insertion targets |
| R06 | Unavailable metadata identifiers missing | Medium | Preserve video and channel identifiers |
| R07 | Invalid UserItem kind accepted | Medium | Restore kind and association validation |

Additional protections restored:
- Persistent quota reservation identity validation.
- Available and distinct preference counting for recommendations.
- Exclusion of previously known videos with unavailable metadata.
- Direct service argument validation.

### Corrective verification

- Regression suite: `tests/test_stage3_restored_regressions.py`.
- All 25 targeted regression cases passed.
- Complete Windows pytest suite: 261 passed, 1 skipped,
  68 subtests passed.
- Ruff, mock concurrency, secret scanner, local-check,
  Brain validation, Skills validation and Phase 5 checks passed.
- Existing tests retained; one analytics fixture updated to supply
  an unavailable item's identifier.

Status: corrected and locally verified on `fix/stage3-regressions`.
Official integration and remote CI verification remain pending
at the time of this entry.

Related reviewed work: PR #32, PR #34 and PR #43.

Verification used synthetic fixtures and mocked HTTP.
Real multi-user deployment, exhaustive security coverage and live
fault injection were not established by these tests.

## Final integration audit (2 December 2026)

See [final audit report](final_audit_2026-12-02.md) for FINAL-01 through FINAL-06 and the numeric JSON-RPC ID follow-up, reproduced defects, repair scope and offline regression evidence. PR #51 includes the numeric-ID implementation at `dcdbdd4` and documentation reconciliation at `9f18d2d`. Offline PR CI passed on both commits. The reviewer confirmed the implementation, tests and reconciled verification counts. This status-only follow-up addresses the remaining wording clarification. Final independent approval and merge remain pending.


## OAuth-only metadata cache regression (4 December 2026)

| ID | Regression | Severity | Corrective action |
|---|---|---|---|
| R08 | OAuth-only video metadata cache accepted empty and partial responses | Medium | Cache only non-empty responses containing every requested video ID, with explicitly confirmed public privacy for every returned video. Add actual-provider regression tests using synthetic OAuth and httpx.MockTransport. |

Final verification completed on 4 December 2026.

- Independent Linux full suite: 287 tests and 101 subtests passed.
- Focused Phase 4 suite: 59 tests and 6 subtests passed.
- Independent OAuth cache checks: 13/13 passed.
- Empty and partial video metadata responses are not cached.
- Regression test confirmed to fail against the original buggy implementation.
- Recorded benchmark: 420/420 calls passed.
- All 5 local verification steps passed.
- Concurrency, Brain, Agent Skills, documentation, and secret-scanning checks passed.
- Local development worktree full suite: 286 passed, 1 skipped, 101 subtests passed.
- No further source-code corrections were requested by the independent reviewer.

The independent verification is complete. The change remains uncommitted
and is awaiting team agreement before PR creation. Credentials, private
review reports, and generated evidence files are excluded from the intended PR.
