---
title: ai-session-02
date: 2026-11-27
authors: [AI assistant]
tags: [ai-session, development-history]
---
# AI-assisted repair and evaluation history

**Requirement trace:** PR-11, SB-2, TQ-8, FR-1..5, NFR-SEC, SK-3.
**Sources:** docs/v1_1_repair_report.md, v1_2_release_report.md, v1_2_1_release_report.md, v1_3_release_report.md, v1_3_1_phase4_report.md; project conversation's user-reported Windows runs. Retrospective summary, not an original session transcript or a human-reviewed commit.

| Work | What worked | Failure / adjustment |
|---|---|---|
| v1.1–v1.2 | Local stdio, OAuth, playlist approval, persistent ledger and improved video/playlist relevance. | FR-2 wrong or empty results; brand terms and weak subject discovery. |
| v1.2.1 | Larger independent sampling and explanations. | Live query terms still included creator aliases; no qualified result. |
| v1.3 | Title subject classification and bounded candidate pre-ranking. Live 3Blue1Brown returned 5 channels, 4 judged relevant; freeCodeCamp returned 4, all judged topical. | Metadata classification errors (real analysis from AI factory title, calculus from trading course), sampling exclusions and weak generic topic labels. |
| v1.3 Claude | User-reported expired token renewed on read-only subscription request; CLI confirmed valid. | No new v1.3.1 live write evidence yet. |
| Phase 3 audit | Reviewed five specs including revised SRS. | Validation field/period/candidate/language defects, stale docs and missing evaluation gates. |
| Phase 4 | Added 43 canonical tests, strict validation, failure-stop instructions, write journal, retention, retry policies. Windows 211 pass/1 skip; 5/5 health checks; ACL screen no unexpected allow entries. | Mocked HTTP and fixture writes not proof of new live behavior; local single-user scope persists. |
| Phase 5 | Actual ingest/refine/query operations in a project copy, current note links and evaluation guide. | Client interaction and human review must be performed by the team; do not invent transcripts or commits. |

## Next actions
Phase 5 client evidence, Phase 6 evaluation, Phase 7 documentation and GitHub, Phase 8 final submission. Human review pending for all AI-authored changes.

[[phase5-stage-evidence]] [[channel-subject-discovery]] [[oauth-refresh-and-local-state]] [[write-outcome-recovery]] [[reliability-and-evaluation-gates]]
