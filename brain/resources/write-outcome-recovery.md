---
title: write-outcome-recovery
date: 2026-11-27
authors: [ChatGPT, Anish Nagubandi]
tags: [reliability, playlist, recovery, phase5]
---

# Write Outcome Recovery & Durable Retention

**Requirement Trace:** FR-5, FR-5.10, OPEN-8, NFR-REL-3, NFR-REL-6, NFR-SEC, DR
**Sources:** `skills/video-to-playlist/SKILL.md`, `docs/srs.md`, `src/yt_mcp/services/persistent_proposals.py`, `src/yt_mcp/tools/registry.py`, `src/yt_mcp/models/proposal.py` (`write_receipt`), `docs/v1_3_1_phase4_report.md`, `docs/data_models.md`, `ADR-015`
**Evidence Status:** Documented workflow contract and Phase 4/7 source architecture; verify implementation and retention behavior against the active repository.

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

## Claiming, Idempotency & Retention (Phase 7 Source Notes)

* `PersistentProposalStore` uses a transactional SQLite `claimed` flag.
* `get_and_validate` recomputes the ordered hash and checks namespace and expiry (completed receipts may be read idempotently).
* `ensure_claim_available` and `claim_write` reject already-claimed or partial proposal IDs.
* An idempotent completed receipt is **not** a new write and must not be treated as permission to repeat playlist creation.
* New proposal IDs are **not** automatically deduplicated against unresolved previous writes; the operator must reconcile the real YouTube account before generating another proposal.
* `forget_reconciled` is local maintenance only, not an MCP tool.
* **Retention policy:** Expired unused proposals are purged during activity; completed receipts and old quota records use a **30-day retention policy** (an engineering decision, not an SRS mandate); unresolved partial/uncertain writes are preserved until reconciled.
* **SRS Open Design Note (OPEN-8):** Tracks process-local TTL cache, non-caching of private library data, local persistent ledger/receipts, and retention review.

## Safety Rules

* Never assume that a timeout means a write failed.
* Never automatically repeat or replay a write with an unknown outcome.
* Do not claim successful playlist creation without a successful server response.
* Preserve the distinction between confirmed and unknown results.
* Require manual user inspection of YouTube before any further write after an uncertain outcome.

## Verification & Limitations

* Phase 4 mocked and recorded tests cover uncertain insertions, old receipts, and retention policies without requiring intentional live network disruption.
* Verify `src/yt_mcp/services/persistent_proposals.py` and test suites in the active repository before marking all recovery guarantees verified.

## Related Notes

[[playlist-approval-invariant]] [[quota-costs]] [[security-and-compliance]] [[index]]
