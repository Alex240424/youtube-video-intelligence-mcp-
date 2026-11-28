# ADR-009: Two-Step Write Flow, Proposal Store, and Cryptographic Verification

**Status:** Accepted  
**Date:** 2026-11-07  
**Deciders:** Team & Antigravity  
**Requirements Trace:** D-9, CON-8, CON-9, FR-5.7..5.9, NFR-SEC-4  
**Distilled Brain Notes:** [[prompt-injection]], [[playlist-constraint-satisfaction]]

## Context
Creating a YouTube playlist modifies the user's external account. To guarantee safety, prevent prompt injection, and adhere to `CON-8` and `CON-9`, playlist creation must only occur after explicit human confirmation of the exact planned items.

## Decision
1. **Separation of Read and Write Tools:**
   - Read Tool: `plan_playlist` executes candidate discovery, filtering, and knapsack selection. Performs 0 write calls.
   - Write Tool: `create_playlist` creates the playlist in YouTube.
2. **Proposal Structure & Hashing:**
   - When `plan_playlist` generates a proposal, it creates an immutable record:
     ```json
     {
       "proposal_id": "prop_<uuid4>",
       "created_at": 1730980000,
       "expires_at": 1730980900,
       "constraints": {...},
       "video_ids": ["vid1", "vid2", ...],
       "total_seconds": 7120,
       "content_hash": "<sha256(canonical_json)>",
       "status": "proposed"
     }
     ```
3. **Execution Guard in `create_playlist`:**
   - `create_playlist(proposal_id="prop_...", confirmed=True)` must be called.
   - Server checks:
     a) Proposal exists in Proposal Store.
     b) `expires_at > current_time` (15-minute TTL).
     c) Status is `"proposed"` (cannot reuse already created proposals).
     d) Content hash matches reconstructed payload.
     e) `confirmed == True`.
   - If any check fails, call is rejected with `PROPOSAL_INVALID` or `VALIDATION_ERROR` and 0 writes occur.

## Consequences
- Positive: Mathematically eliminates prompt injection bypasses.
- Negative: Users have 15 minutes to confirm before proposals expire and must be re-planned.
