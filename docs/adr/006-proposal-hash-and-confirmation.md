# ADR-006: Proposal Content Hash and Two-Step Write Flow

**Status:** Historical design proposal (reconciled with ADR-015; team ratification pending)\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** CON-8, FR-5.6\
**Affected Specs:** L1, L6, L5\
**Distilled Brain Notes:** [[hash-bound-proposals]], [[playlist-approval-invariant]], [[write-outcome-recovery]]

## Context
Creating playlists modifies the user's YouTube account. We need content integrity over proposed items, explicit user confirmation before external writes, and safe handling when write outcomes are uncertain or retried.

## Decision
Two-step proposal flow (reconciled with ADR-015):
1. **Plan Phase (`plan_playlist`):** Builds a proposal with exact seconds, inclusive `max_video_seconds` boundary, and SHA-256 `content_hash` over `user_ns`, `constraints`, and **ordered** `video_ids` (preserving sequence rather than sorting).
2. **Write & Approval Boundary (`create_playlist`):** Content hash verification checks proposal integrity only—it is **not** a substitute for independent user authorization (`APPROVE <proposal_id>` via local terminal/dialog per ADR-015). Proposals expire after their configured TTL (30 minutes / 1800s noted in `docs/data_models.md`; 15-minute figure in earlier draft ADR-009 is noted as a discrepancy pending ratification).
3. **State & Recovery (per ADR-015):** Proposals use atomic claiming, state transitions, replay receipts for completed proposals, and explicit handling of partial/uncertain write outcomes rather than blind retries.

## Consequences
- Positive: Detects proposal tampering and separates content integrity from independent user approval and write recovery.
- Negative: TTL values (15 min vs. 30 min) and exact persistence details remain subject to ADR-015/implementation verification.
