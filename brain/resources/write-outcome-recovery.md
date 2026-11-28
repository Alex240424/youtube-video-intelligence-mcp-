---
title: write-outcome-recovery
date: 2026-11-27
authors: [ChatGPT, Anish Nagubandi]
tags: [reliability, playlist, recovery, phase5]
---

# Write Outcome Recovery & Durable Retention

**Requirement Trace:** FR-5, FR-5.10, OPEN-8, NFR-REL-3, NFR-REL-6, NFR-SEC, DR
**Sources:** `skills/video-to-playlist/SKILL.md`, `docs/srs.md`
**Evidence Status:** Documented workflow contract and retention notes; active source-code and test verification for transactional claiming, receipt retention, and unresolved-write preservation is pending.

## Purpose

Handle playlist creation operations where the server reports a partial or uncertain outcome without accidentally duplicating writes.

## Outcome Classification

When a partial or uncertain outcome is reported, the workflow must distinguish:

1. **Confirmed additions:** Videos confirmed as successfully added.
2. **Confirmed failures:** Operations confirmed as unsuccessful.
3. **Unknown outcomes:** Operations for which success or failure cannot be established.
4. **Unattempted items:** Items that were not submitted for processing.
5. **Playlist ID:** The created playlist identifier, if known.

The actual playlist URL must only be returned after a successful server response.

## Recovery Procedure

1. Persist write progress before each non-idempotent API operation.
2. Inspect the structured error details returned by the server.
3. Report the known playlist ID, confirmed additions, confirmed failures, unknown outcomes, and unattempted items.
4. Stop the current workflow immediately.
5. Ask the user to inspect YouTube manually before any further write operation.
6. Do not automatically retry or replay an operation with an uncertain outcome.
7. If a stored receipt is available, read it using `analyze_playlist` with the corresponding `proposal_id`.

## Claiming, Idempotency & Retention Notes

* Transactional claiming (such as `PersistentProposalStore` claim checks), receipt lookup/idempotency, and preservation of unresolved writes are documented in project/reference notes; verify exact active source file and test coverage before treating them as proven in code.
* An idempotent completed receipt is **not** a new write and must not be treated as permission to repeat playlist creation.
* New proposal IDs must not be assumed to deduplicate automatically against unresolved prior writes; inspect the real account state before generating or executing another write.
* **Retention policy:** Expired unused proposals are purged during activity; completed receipts and old quota records use a **30-day retention policy**, which is an **engineering decision rather than an SRS requirement**; unresolved partial/uncertain writes are preserved until reconciled.
* **SRS Open Design Note (OPEN-8):** Tracks process-local TTL cache, non-caching of private library data, local persistent ledger/receipts, and retention review.

## Safety Rules

* Never assume that a timeout means a write failed.
* Never automatically repeat or replay a write with an unknown outcome.
* Do not claim successful playlist creation without a successful server response.
* Preserve the distinction between confirmed and unknown results.
* Require manual user inspection of YouTube before any further write after an uncertain outcome.

## Verification & Limitations

* Source and test references for transactional claiming, receipt retention, and unresolved-write preservation should be confirmed directly against the current repository's implementation and test suite.

## Related Notes

[[playlist-approval-invariant]] [[quota-costs]] [[security-and-compliance]] [[index]]
