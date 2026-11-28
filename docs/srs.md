# Requirements Baseline and Implementation Reconciliation

**Review date:** 27 November 2026

## Authoritative Requirements Source

The authoritative requirements source for this project is the revised team Software Requirements Specification (SRS), version 0.2, dated 9 November 2026.

Repository copy: [Software Requirements Specification PDF](Software_Requirements_Specification.pdf).

**Source verification:** The repository PDF is 17 pages and its SHA-256 fingerprint matches the revised 9 November 2026 source fingerprint configured in the team automation kit. This verifies file identity against that reference. It does not independently establish approval or implementation compliance.

This Markdown document is a reconciliation companion. It does not replace the PDF, modify approved requirements, or waive any requirement. Exact requirement wording and M (Must) / S (Should) priorities remain in the PDF.

Any earlier Markdown SRS draft is historical; this document is a reconciliation companion and does not replace the authoritative PDF.

## Product Scope

The revised SRS defines:

- FR-0: Common behaviour and input validation.
- FR-1: Similar-video discovery.
- FR-2: Similar-channel discovery.
- FR-3: Recommendations based on liked videos, subscribed channels and playlist items. Watch history must not be used or claimed.
- FR-4: Engagement analysis.
- FR-5: Constrained playlist proposal and confirmed playlist creation.
- SK-1: Video-to-playlist product skill.
- SK-2: Local-check skill.
- SK-3: Second-brain workflow skills.

The project is constrained to the official YouTube Data API. Scraping and unofficial APIs are outside scope.

The SRS also defines MCP, YouTube API, OAuth and fixture interfaces, alongside security, quota, reliability, maintainability, testing, compliance, usability, documentation, performance, scalability, availability, compatibility and ranking-accuracy requirements.

The system's intended local stdio MCP architecture and metadata-only processing are engineering scope decisions that must remain consistent with the approved SRS.

## Open Issues and Current Engineering Decisions

The following table records project-level engineering decisions and outstanding verification. These entries are not amendments to the SRS and must not be treated as approved requirements unless the team ratifies them.

| Issue | Current decision or recorded evidence | Remaining work |
|---|---|---|
| OPEN-1 | Proposed ±10% total-duration tolerance, exact-second calculations and inclusive maximum video length | Team review and ratification |
| OPEN-2 | Proposed Python 3.12+, Pydantic, JSON Schema, unittest, HTTPX, SQLite and Ruff CI | Verify implementation and remote lint run |
| OPEN-3 | Local stdio JSON-RPC; OAuth handled outside the repository | Confirm final multi-user scope |
| OPEN-4 | Nine proposed canonical tools | Review tool schemas against the SRS |
| OPEN-5 | Proposed default of 10 results and maximum of 25 | Team review |
| OPEN-6 | Proposed category IDs, week/month/year buckets and half-open UTC periods; subscriptions have category and duration marked N/A | Verify metadata limitations and team agreement |
| OPEN-7 | Local quota weights of 1/100/50 remain distinct from Google quota; reference runtime evidence covers persistent live HTTP-attempt accounting, in-memory recorded-mode accounting, pre-call reservation and Pacific Time reset | See ADR-016 Sections 3 and 5; verify integrated implementation, tests and Google quota references before release |
| OPEN-8 | Reference cache uses an in-memory backend, 24-hour public metadata TTL, 6-hour search TTL and 15-minute private TTL parameter; private live account responses are not cached. Persistent quota ledger and receipts remain a separate requirement.| See ADR-016 Sections 4 and 5; verify integrated cache behaviour, invalidation, persistent ledger and receipt storage, recovery and retention.|
| OPEN-9 | Five skills and MCP resources are documented; native client discovery remains unverified | Verify native client discovery |
| OPEN-10 | Previously recorded evidence: 840 recorded and 12 live observations | Verify source data, team targets, live p95 and CI evidence |
| OPEN-11 | MCP protocol version 2024-11-05; Claude Desktop recorded as tested | Confirm final demonstration client |
| OPEN-12 | Proposed fixed-slot P@5, returned precision and coverage metrics | Human evaluation and broader live sampling |

## Requirement Traceability

Section 10 of the revised SRS contains an initial traceability matrix. The source itself describes this matrix as initial and subjective, subject to later revision.

It must therefore be treated as preliminary rather than complete verification evidence.

The revised SRS includes traceability references for functional requirements, skills and non-functional requirements. Some entries are incomplete and need to be reconciled with actual implementation, issues, pull requests and test results.

No implementation or test result is claimed solely because a requirement appears in the traceability section.

## Source and Verification Notes

- The original PDF remains unchanged.
- The repository PDF matches the revised source fingerprint configured in the team automation kit.
- The requirements in this companion are summaries; consult the PDF for exact wording and priorities.
- Engineering decisions remain subject to team review where indicated.
- Implementation, testing, CI and reviewer approval must be verified independently.
- Missing documentation or implementation evidence must be reported as outstanding, not assumed complete.

## Related Research

Relevant technical notes are maintained in the project's Second Brain:

- `brain/resources/provider-interface.md`
- `brain/resources/quota-costs.md`
- `brain/resources/strict-preflight-validation.md`
- `brain/resources/oauth-scopes.md`
- `brain/resources/reliability-and-evaluation-gates.md`
- `brain/resources/playlist-approval-invariant.md`
- `brain/resources/channel-subject-discovery.md`
