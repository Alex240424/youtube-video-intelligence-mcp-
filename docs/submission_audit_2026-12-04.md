# Submission audit — 4 December 2026

> **Latest acceptance evidence (4 December 2026, 22:53 IST):** [Final acceptance summary](final_acceptance_2026-12-04.md) records the final Windows tests, recorded demonstration, successful live OAuth refresh and live read/planning checks. Live writes, native client skill walkthrough, final review and remote release remain unverified. Earlier counts and pending-read statements below are historical.

> **Later local evidence update (4 December 2026):** see [final group evidence](final_group_evidence_2026-12-04.md) for the current candidate, 174/177 proposed mapped records, cache changes, prior remote evidence and remaining gates. Earlier counts and status statements below describe historical snapshots.

**Status:** locally verified academic submission candidate; human review and remote release acceptance pending.

## Scope and provenance

Audited the uploaded Git archive (archive comment `8ced628625469a47d2eb3514f5e3cde9cac7cf8f`) against the supplied `Project_1_YouTube_MCP`, `SDLC_and_Workflow` and `Youtube_MCP_SRS` PDFs. The SRS inside `docs/Software_Requirements_Specification.pdf` is byte-identical to the separately supplied SRS (SHA-256 `99156ee6b6abb4fc1b0a3a5fd7ed5a6db1cb9383eb9f8843ce6daf1f98fd7271`). No requirements PDF, ranking label, prior result or original team attribution was altered. Existing historical status statements refer to earlier snapshots, not refreshed remote facts. The canonical runtime is `src/yt_mcp`; `src/youtube_mcp` remains for legacy regression coverage. No new release version is asserted.

## Reproduced findings and repairs

| ID | Finding | Repair / evidence |
|---|---|---|
| SUB-01 | TQ-5 in Project Statement p.2 requires a separate scheduled live workflow; the archive had manual dispatch only. | Weekly Monday 03:17 UTC schedule plus manual dispatch, serialized workflow, no PR trigger, read-only public metadata with three local list credits per invocation under default configuration. The exact weekly time is a proposed conservative default, not a team-approved ADR decision. Missing API key fails before constructing a provider. Explicit key-only operation prevents loading a local OAuth record; HTTP client is closed. Live execution pending. |
| SUB-02 | Recorded-mode synthetic channel URL bypass accepted the short-video host and userinfo, contrary to validation in the canonical identifier parser. | Consistent scheme/host/userinfo and type validation; keep valid synthetic IDs and official channel URLs. Invalid input is rejected with zero quota spent. |
| SUB-03 | Invalid `YT_PROVIDER` values silently selected recorded mode, potentially presenting a fixture demonstration as live. | Literal configuration values `recorded` and `live`; invalid configuration fails at validation. |
| SUB-04 | `local-check` used unittest discovery and omitted pytest-only regression cases. | Run the full pytest suite via a bounded offline subprocess; update skill and execution guide. Real stdio initialization and read-only fetch remain steps 3–4. |
| SUB-05 | Secret scanner lacked GitHub token patterns and skipped directory symlinks before inspecting them. | Detect common GitHub token formats without printing values; inspect symlinks before directory handling and check ignored paths relative to the scan root. This is not a complete secret scanner or Git history audit. |

Six new regression methods in `tests/test_submission_audit.py` exercise the workflow configuration, missing key, fixture URL rejection, provider selection, full-suite local-check and token pattern detection. Original tests preserved. Documentation, traceability status, changelog and AI session note updated. The SRS and historical ADRs are preserved; the new schedule remains subject to ratification.

## Fresh offline verification

Linux, Python 3.13.5, `PYTHONPATH=src`, `YT_PROVIDER=recorded`. See `evaluation/submission_2026-12-04/` for command outputs. No live credentials used.

| Check | Result |
|---|---|
| Original pytest baseline | 275 passed; 101 subtests passed |
| Corrected pytest suite | 281 passed; 104 subtests passed |
| New focused tests | 6 passed; 3 subtests passed |
| Local-check | All 5 steps passed; full pytest suite |
| Secret scan | 0 detected violations |
| Skills | 5 validated |
| Second brain | 55 notes, 0 broken links |
| Docs validation | 9 matching schemas; 165 formal + 12 OPEN IDs; 45 active note metadata records |
| Offline MCP demo | Passed |
| Recorded product skill | Passed (denied approval, simulated approval, replay, closing analytics) |
| Scratch brain refinement | Passed |
| Recorded benchmark | 420/420 successful calls, all 14 provisional targets met; 28,080 simulated credits across independent runs |
| Ranking | Evaluator completed, but quality remains below historical target: combined fixture fixed-slot P@5 = 10%; historical live rescoring = 86.7%, not a new live run |
| Mock concurrency | Passed; not actual multi-account deployment |

Ruff and google-auth-oauthlib were not installed in this environment; package installation was unavailable. The Python 3.12 dependency installation, Ruff lint, OAuth authorization, scheduled live workflow execution, real playlist write and final client demonstration have not been verified here. The existing test suite uses synthetic/mocked inputs and does not require live secrets. No absolute claim of defect-free software is made.

## Requirements and acceptance audit

| Area | Assessment |
|---|---|
| FR-1–FR-5, tools/resources (Project Statement pp.1–2) | Implemented and exercised in recorded tests. Live end-to-end acceptance is not newly verified. |
| SE-1–SE-4, SE-6–SE-7 (SDLC pp.1–2) | SRS, architecture, diagrams, ADRs, plan, provider abstraction and user/API documentation present. Team ratification remains pending. |
| SE-5 (SDLC p.1) | 177 records; 16 issue and 16 PR URLs valid-format; 161 of each still pending. No invented links. |
| SB-1–SB-6, skills (SDLC pp.1–2) | PARA, index, log, stage reviews, notes, five skills and AI-session documentation present and locally validated. Past per-stage evaluations and all-member authorship cannot be independently established from ZIP. |
| TQ-1–TQ-8, security (Project Statement p.2; SDLC p.2) | Local regression, stdio system, mock HTTP, quota, scanner and skill tests pass. Separate scheduled live workflow configured. Remote/live tests and historical per-stage records require verification. |
| Stage 4 (SDLC p.3) | Live FR demonstration, product skill, local-check, brain-query, requirement walkthrough and final release tag require real team/client/repository evidence. |

## Outstanding release blockers / limitations

- Read-only lookup of private repository PR #51 returned HTTP 404; current main status, PR approvals, CI and release tag are not independently verified. Historical repository documents mention PR #14 lacking a recorded approval, PR #51 pending final approval/merge, and genuine prior CI runs. Those are historical evidence only. Do not claim new approvals or merge any unreviewed changes.
- 161 issue and 161 PR mappings remain pending, and the 16 existing links in each field are format-checked only. Genuine GitHub evidence is required to complete SE-5. No remote modifications made.
- The fixed-slot synthetic P@5 of 10% is below the historical provisional 60% target. Strict abstention and sparse fixture retrieval are documented. Do not relabel results, lower thresholds for grading, or present historical live rescoring as fresh testing. Independent human label review, broader live sampling and formal target decisions remain open.
- Local single-user design and mock concurrency are not proof of production multi-user isolation. Full OAuth/live security assurance and per-stage human process evidence are not established.
- The ZIP is a locally tested candidate, not an assertion of complete compliance, release or production readiness. Human review and real release gates are mandatory before updating the remote.
