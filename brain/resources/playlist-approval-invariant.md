---
title: playlist-approval-invariant
date: 2026-11-27
authors: [ChatGPT]
tags: [security, playlist, confirmation]
---

# Playlist Approval Invariant

**Requirement Trace:** FR-5, NFR-SEC  
**Source:** `skills/video-to-playlist/SKILL.md`  
**Evidence Status:** Documented workflow contract; implementation verification pending.

## Purpose

Prevent unauthorized playlist creation by requiring the user to review a specific playlist proposal and independently approve it through a trusted local interface.

## Approval Requirements

1. **Proposal Review:** The user must see the exact selected videos, total duration, visibility, proposal expiry, estimated write quota and constraint report.
2. **Explicit Chat Confirmation:** The user must explicitly confirm that they want the displayed proposal created.
3. **Proposal Binding:** The write request must use the exact `proposal_id` and its `content_hash` as the `confirmation_token`.
4. **Independent Local Approval:** The server separately displays the exact stored proposal through a trusted local terminal or optional native desktop dialog.
5. **Human Approval:** The human must type `APPROVE <proposal_id>` locally.
6. **No Simulated Approval:** An AI agent or automation must never type or simulate the local approval on the user's behalf.
7. **Validation:** OAuth authorization, quota budget, proposal expiry and confirmation errors must be respected.
8. **Fresh Proposal:** If constraints change or the proposal expires, generate a fresh proposal before proceeding.

## Stop Conditions

Do not perform a playlist creation write when:

- The user declines or gives ambiguous confirmation.
- Required constraints are unmet.
- The proposal has expired.
- Independent local approval is missing.
- OAuth authorization or quota requirements are not satisfied.

## Outcome Handling

If the operation reports a partial or uncertain outcome, stop further writes. Report known playlist IDs, confirmed additions, confirmed failures, unknown outcomes and unattempted items. Ask the user to inspect YouTube before any further write attempt.

## Related Notes

[[security-and-compliance]] [[strict-preflight-validation]] [[oauth-scopes]]

## Verification Limitations

This note records the workflow contract in the existing skill documentation. It does not independently establish that the server implementation enforces every invariant. Implementation and regression-test evidence must be reviewed separately.
