---
title: write-outcome-recovery
date: 2026-11-27
authors: [ChatGPT]
tags: [reliability, playlist, recovery]
---

# Write Outcome Recovery

**Requirement Trace:** FR-5, OPEN-8, NFR reliability requirements  
**Sources:** `skills/video-to-playlist/SKILL.md`, `docs/srs.md`  
**Evidence Status:** Documented workflow contract; recovery implementation and persistence design remain unverified.

## Purpose

Handle playlist creation operations where the server reports a partial or uncertain outcome, without accidentally duplicating writes.

## Outcome Classification

When a partial or uncertain outcome is reported, the workflow must distinguish:

1. **Confirmed additions:** Videos confirmed as successfully added.
2. **Confirmed failures:** Operations confirmed as unsuccessful.
3. **Unknown outcomes:** Operations for which success or failure cannot be established.
4. **Unattempted items:** Items that were not submitted for processing.
5. **Playlist ID:** The created playlist identifier, if known.

The actual playlist URL must only be returned after a successful server response.

## Recovery Procedure

1. Inspect the structured error details returned by the server.
2. Report the known playlist ID, confirmed additions, confirmed failures, unknown outcomes and unattempted items.
3. Stop the current workflow.
4. Ask the user to inspect YouTube before any further write operation.
5. Do not automatically retry an operation with an uncertain outcome.
6. If a stored receipt is available, it can later be read using `analyze_playlist` with the corresponding `proposal_id`.

## Idempotency

An idempotent completed receipt is not a new write. Reading an existing receipt must not be treated as permission to repeat playlist creation.

## Persistence and Open Design Decision

The SRS records the following open design decision:

**OPEN-8:** Process-local TTL cache; private library not cached; local persistent ledger/receipts; retention review.

The final persistence, receipt-retention and recovery implementation decisions remain open and require explicit design review.

## Safety Rules

- Never assume that a timeout means a write failed.
- Never automatically repeat a write with an unknown outcome.
- Do not claim successful playlist creation without a successful server response.
- Preserve the distinction between confirmed and unknown results.
- Require user inspection before any further write after an uncertain outcome.

## Related Notes

[[playlist-approval-invariant]] [[quota-costs]] [[security-and-compliance]]

## Verification Limitations

This note records the existing skill contract and SRS open decision. It does not prove that persistent receipts, automatic reconciliation, exactly-once execution or recovery mechanisms are implemented.
