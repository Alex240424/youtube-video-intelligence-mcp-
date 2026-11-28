---
title: playlist-approval-invariant
date: 2026-11-27
authors: [ChatGPT, Anish Nagubandi]
tags: [security, playlist, confirmation, phase5]
---

# Playlist Approval Invariant

**Requirement Trace:** FR-5, CON-8, CON-9, SK-1.3, SK-1.4, NFR-SEC, NFR-SEC-4
**Sources:** `skills/video-to-playlist/SKILL.md`, `src/yt_mcp/models/proposal.py` (`compute_proposal_hash`), `src/yt_mcp/services/proposal_store.py`, `src/yt_mcp/services/persistent_proposals.py`, `src/yt_mcp/approval.py`, `docs/architecture.md`, `ADR-015` (pending human review)
**Evidence Status:** Documented workflow contract with source references; verify implementation and regression tests separately against the current codebase.

## Purpose

Prevent unauthorized playlist creation by requiring the user to review a specific playlist proposal and independently approve it through a trusted local interface.

## Proposal Binding & Hash Invariant

* The proposal hash binds user namespace, constraints, and the ordered video ID list using canonical JSON and SHA-256 (`compute_proposal_hash`).
* The hash is an integrity binding, **not** a secret and **not** proof of human approval.
* Default proposal TTL is **1800 seconds** (30 minutes).
* A matching `proposal_id` and `content_hash` (`confirmation_token`) **plus** independent trusted local approval are both required before any write executes.

## Approval Requirements

1. **Proposal Review:** The user must see the exact selected videos, total duration, visibility, proposal expiry, estimated write quota, and constraint report.
2. **Explicit Chat Confirmation:** The user must explicitly confirm that they want the displayed proposal created.
3. **Proposal Binding:** The write request must use the exact `proposal_id` and its `content_hash` as the `confirmation_token`.
4. **Independent Local Approval:** The server separately displays the exact stored proposal through a trusted local terminal or native desktop dialog.
5. **Human Approval:** The human must type `APPROVE <proposal_id>` locally.
6. **No Simulated Approval:** An AI agent or automation must never type or simulate the local approval on the user's behalf.
7. **Validation:** OAuth authorization, quota budget, proposal expiry, and confirmation errors must be respected.
8. **Fresh Proposal:** If constraints change or the proposal expires, generate a fresh proposal before proceeding.

## Local Approval UI Mechanics (Phase 7 Source Notes)

* `approval.py` uses native Tk with a read-only JSON preview and exact typed phrase, failing closed on cancellation, missing GUI, or expiry.
* Terminal mode reads from the controlling terminal rather than MCP protocol `stdin`.
* The local UI mode is selected by the host environment, never by an MCP tool argument.

## Stop Conditions

Do not perform a playlist creation write when:

* The user declines or gives ambiguous confirmation.
* Required constraints are unmet.
* The proposal has expired.
* Independent local approval is missing or cancelled.
* OAuth authorization or quota requirements are not satisfied.

## Outcome Handling

If the operation reports a partial or uncertain outcome, stop further writes. Report known playlist IDs, confirmed additions, confirmed failures, unknown outcomes, and unattempted items. Ask the user to inspect YouTube before any further write attempt.

## Verification & Limitations

* Canonical fixture tests verify denial, approved creation, and idempotency.
* Earlier user live evidence verified human approval (private playlist screenshot retained outside publication); do not treat fixture approval simulation as a live account write.
* Implementation and regression-test evidence in the current branch must be reviewed separately before marking invariants verified.

## Related Notes

[[hash-bound-proposals]] [[write-outcome-recovery]] [[security-and-compliance]] [[strict-preflight-validation]] [[oauth-scopes]] [[index]]
