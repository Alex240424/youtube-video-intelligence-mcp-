# Final acceptance evidence — 4 December 2026

**Candidate:** v1.3.1, local corrective snapshot; not a published GitHub release. This update packages the group-supplied terminal outputs and report files. It supersedes earlier pending-local-test and pending-live-read statements; earlier results remain historical. No new human review, remote CI, release or live write is claimed. No runtime code, requirements, labels or historical results have been changed in this packaging update.

## Latest Windows local verification (group-reported terminal output)

- Full pytest: 293 passed, 1 skipped, 104 subtests passed (11.24 s).
- Selected Ruff rules E9,F63,F7,F82: passed.
- Local-check: all five steps passed; second full pytest invocation also passed (10.28 s).
- Secret scanner: zero detected violations. Five skill files validated; 55 Brain notes, zero broken links.
- Phase 7: nine documented schemas, 165 formal requirement IDs and 12 open tracking IDs, 177 unique records, 45 active Brain frontmatter records; 174 issue/PR URL pairs populated, three pending. URL validation does not establish review or acceptance.
- Mock concurrency: 20 requests per synthetic session, 11 credits and 9 cache hits each; shared ledger 22 credits, zero outstanding reservations; cross-namespace proposal access denied; reservation race one admitted and one rejected. This is not real multi-account deployment.
- Staged diff check and original candidate ZIP integrity passed.

## Current recorded demonstration

The [Windows offline demo report](../evaluation/submission_2026-12-04/windows_final_demo.txt) records exit code 0 for all four scripts: phase5_verify, phase5_refine_scratch, demo and phase6_ranking. All five functional areas exercised using synthetic fixtures. Playlist write was denied without approval and succeeded after fixture-only simulated approval. Closing analytics: two videos, 1750 seconds, two channels. No live API calls in these demonstrations. Scratch Brain refinement passed; no synthetic changes merged into the production Brain.

## Current live read-only acceptance

Group-supplied output at approximately 22:47 IST: live public metadata contract passed, one local credit. At 22:49 IST, the existing OAuth access token was expired and a refresh token was available. A real MCP stdio call to analyze_engagement with scope subscriptions and month bucket returned ok=true, spent one local credit, and the access token status changed to VALID. Exit code 0. Private account output was suppressed. This establishes a current authenticated read and automatic token refresh, not full OAuth scope or multi-account certification.

The [live acceptance report](../evaluation/submission_2026-12-04/windows_live_acceptance.txt), dated 22:53:11 IST, records:

| Workflow | Result | Local budget credits |
|---|---|---:|
| FR-1 similar videos | ok=true; five results | 204 |
| FR-2 similar channels | ok=true; five results | 451 |
| FR-3 recommendations | ok=true; five results; watch history not used | 120 |
| FR-4 engagement | ok=true in preceding authenticated read | 1 |
| FR-5 planning | ok=true; six videos, 1647 seconds; confirmation required | 201 |

The four workflows in the report consumed 976 conservative local credits; remaining local balance 9023. These are not Google Cloud dashboard quota units. The requested duration was 1800 seconds; achieved 1647 seconds (27m 27s), 8.5% below target, within the configured +/-10% tolerance. Other individual constraints and ranking relevance cannot be independently evaluated from the compact summary because result contents were suppressed. No real playlist creation was requested. The tests use a scripted MCP client, not a native AI-client skill walkthrough.

## Remaining acceptance limitations

- Live playlist creation after genuine trusted user approval and closing live playlist analytics, plus actual native AI-client product skill/local-check/brain-query demonstration, remain unverified for this snapshot. The recorded simulation is not a substitute.
- Ranking evaluator completed, but synthetic fixed-slot P@5 = 10% (3/30), below provisional 60%; returned-only precision 3/3. Historical live fixed-slot P@5 = 86.67% (13/15), not a new live relevance evaluation. Five returned results do not establish relevance.
- Pending traceability links: NFR-CMP-2, SB-4, SB-6; 174/177 link coverage is not requirement compliance. Cloud project conduct, note authorship and complete process evidence require actual team confirmation. Formal targets, labels and scope decisions remain open.
- Existing GitHub PR #51 merged and approved, prior main offline CI passed, per group-supplied GitHub output. Earlier PR approval exceptions remain. New local corrections have not been independently approved through a new PR or run on remote CI. Scheduled live Actions execution, final tag/release and final group acceptance are not established. Do not claim full SDLC compliance or remote integration.
- Real simultaneous independent Google accounts, actual no-channel account behavior and broader live performance sampling remain unverified.

Group members should record their actual review and acceptance separately, with real names, dates and outcomes, only after completing it. This note does not sign on behalf of any team member.
