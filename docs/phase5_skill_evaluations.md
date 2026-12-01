# Phase 5 Agent Skills evaluation — v1.3.1

Date: 2026-11-27. These are actual authoring-assistant file operations and recorded-mode tests, not fabricated Claude transcripts. This report is a draft for human review. Course stage submission evaluations and live client acceptance must be captured at the appropriate stage; no retrospective sign-off is claimed.

| ID / skill | Expected | Actual | Status / evidence |
|---|---|---|---|
| P5-01 brain-ingest | Source, date, authors, requirements, summary, inbox and log | Created ten distinct notes from revised SRS, canonical source/config and release reports; ten ingest rows | Pass, AI-assisted vault operations; `brain/log.md`, new resource frontmatter |
| P5-02 brain-refine | PARA placement, duplicates and broken links, backlinks, index and log | Moved ten notes inbox to Resources; linked each related note; rebuilt index; clarified nine older notes; scratch duplicate merged preserving unique observation/source, intentional misspelled wikilink repaired; before validator nonzero and after zero | Pass, AI-assisted operations and scratch exercise; no synthetic defect committed |
| P5-03 brain-query | Retrieve notes and answer using stored knowledge, draft decision, log gaps | Answered hash/approval/recovery question using seven stored notes, identified open gates and drafted review decision | Pass for authoring assistant, `docs/phase5_brain_query.md`; live Claude query pending |
| P5-04 local-check | Build, tests, server start, read-only fetch, status in order | User reported Windows 5/5, 212 collected/211 passed/1 skip in Phase 4; fresh packaged verification below | Pass, local scripted workflow; run again on submission day |
| P5-05 video-to-playlist | Inspect, discover, plan, consent stop, create, analyze | RecordedProvider: seed inspected, one similar video, feasible 1750-second proposal; no approval rejected at zero credits; fixture-only approval simulated, two videos across two channels created; actual fixture playlist read; replay idempotent, zero cost | Pass, scripted only; live Claude skill acceptance pending |
| P5-06 skill exposure | List and read each MCP skill resource | Five resource texts matched local files | Pass, `scripts/phase5_verify.py` |
| P5-07 failure/safety branches | Stop on missing seed, no similar results, decline; budget and injection guard; uncertain writes never replay | Existing canonical Phase 4 tests exercise branches; see exact tests below | Pass, scripted/mocked; Claude compliance not inferred |

## Repeatable checks

`python scripts/phase5_refine_scratch.py` reproduces the isolated duplicate and broken-link exercise. `python scripts/phase5_verify.py` verifies skill resource contents, ten new research notes and backlinks, and the recorded-only positive product flow (with explicit simulated fixture approval). `python scripts/local_check.py` verifies the full existing regression suite. `python scripts/validate_brain.py`, `python scripts/validate_skills.py`, `python scripts/secret_scanner.py` verify structure and scanner patterns. The original Phase 4 suite is unchanged.

Negative tests in `tests/test_phase4_compliance.py`: `CanonicalSkillTests.test_scripted_skill_missing_seed_and_empty_similarity_stop`, `test_skill_deny_and_insufficient_budget`, `test_metadata_prompt_injection_cannot_approve`, `WriteReceiptTests.test_uncertain_item_journal_and_no_replay`, `test_no_channel_does_not_write`, `CanonicalStdioTests.test_fixture_only_write_workflow_via_stdio`. These are not live client evidence.

## Live evidence ledger (fill only after execution)

| Case | Expected | Actual | Status |
|---|---|---|---|
| L1 Claude v1.3.1 read-only | Valid tool response, no account write | Seed metadata and similarity tool succeeded per user transcript | PASS (user-reported) |
| L2 Claude skill valid seed | Steps 1–3, exact feasible proposal, STOP before creation | 3 videos, 1737 seconds, private; stopped before creation | PASS (user-reported; native skill loading not established) |
| L3 User explicitly declines | No create tool call, no write | Pending | NOT RUN |
| L4 Fresh proposal + chat consent + local approval | Create exact private playlist once, closing analysis; no bypass | User confirmed local dialog approval; receipt and screenshot show exact private 3-video playlist, 1737 seconds, 3 channels, no failed/unknown items | PASS (user-reported + screenshot; approval dialog screenshot absent) |
| L5 Invalid/missing seed | Error, no discovery/planning/write | Attached SKILL.md read per Claude; INVALID_INPUT, field video, zero credits, no subsequent calls | PASS (user-reported) |
| L6 Brain query in Claude | Correct citations and explicit knowledge limits | Attached notes, grounded answer, decision draft and read-only log suggestion | PASS (user-reported) |
| L7 Team local-check on final workspace | Five PASS, zero real API calls | Windows Phase 5 local-check 5/5, 212 collected, one POSIX skip | PASS (user-reported) |
| L8 Brain ingest/refine by team | Note changes, source and log, review through real PR | Pending | NOT RUN |

For each record date, baseline, provider mode, client, input, ordered tool calls, result/error, observed quota difference (local credits), screenshot or sanitized transcript reference, reviewer and pass/fail. Use no private playlist IDs or library data in the public repository. Keep personal evidence outside the repo. Do not invent issue/PR numbers or reviewer names.

## Phase 5 client evidence addendum (2026-11-27)

User-provided Claude transcripts and private playlist screenshot were reviewed in the conversation; personal playlist/proposal IDs and screenshots are intentionally not committed. The actual live workflow consumed 507 local credits including 201 for creation. User manually observed and approved the independent dialog but did not capture its screenshot. The first failure-path client attempt could not discover the skill natively; the repeated test with attached SKILL.md explicitly reported reading it and obeyed SK-1.9. Native automatic Claude skill discovery remains unverified. Explicit live decline not repeated; fixture denial passed. Team Brain ingest/refine PRs and human review remain pending.
