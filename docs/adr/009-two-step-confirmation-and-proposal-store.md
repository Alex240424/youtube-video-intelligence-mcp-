# ADR-009: Two-Step Write Flow, Proposal Store, and Cryptographic Verification

**Status:** Historical design proposal (superseded in part by ADR-015 for observed v1.3.1 behavior; team ratification pending)\
**Date:** 2026-11-07\
**Deciders:** Team\
**AI assistance:** Antigravity (drafting assistance)\
**Requirements Trace:** D-9, CON-8, CON-9, FR-5.7..5.9, NFR-SEC-4, NFR-REL-3/6\
**Distilled Brain Notes:** [[hash-bound-proposals]], [[playlist-approval-invariant]], [[write-outcome-recovery]]

## Context
Creating a YouTube playlist performs an external write. Historical ADR-009 drafted a proposal store and confirmation flow; ADR-015 documents the reconciled integrity, independent local approval, and write-recovery model.

## Decision
Reconciled with ADR-015:
1. **Read vs. Write Separation:** `plan_playlist` constructs a proposal without external writes; `create_playlist` requires a valid proposal, matching `content_hash` over ordered `video_ids`, non-expired TTL, and independent user approval.
2. **Integrity vs. Authorization:** Hashing proposal contents (`user_ns`, `constraints`, ordered `video_ids`) verifies integrity only and does not authorize execution on its own; independent human approval (`APPROVE <proposal_id>` via local terminal or dialog per ADR-015) is required.
3. **Expiry & Write Recovery:** Proposals expire after their TTL (note: 15 minutes in this draft vs. 1800s / 30 minutes in `docs/data_models.md`, pending team ratification). Write execution uses atomic claim/state tracking, idempotent replay of completed receipts, and explicit reporting for partial or uncertain outcomes rather than automatic retries.

## Consequences
- Positive: Aligns proposal hashing, expiry, independent approval, and write recovery with ADR-015.
- Negative: Resolves historical draft wording while leaving final policy ratification and Stage 3 runtime verification open.
