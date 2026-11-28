# ADR-006: Proposal Content Hash and Two-Step Write Flow

**Status:** Accepted  
**Date:** 2026-11-20  
**Deciders:** Luminous Group & Antigravity  
**Resolves:** CON-8, FR-5.6  
**Affected Specs:** L1, L6, L5  
**Distilled Brain Notes:** [[prompt-injection]], [[playlist-constraint-satisfaction]]

## Context
Creating playlists is a destructive write operation on the user's YouTube account. We must ensure: (a) explicit user confirmation is required for every write, and (b) a compromised proposal (tampered by malicious metadata) cannot substitute a different video list.

## Decision
Two-step proposal flow:

1. **Plan Phase (`plan_playlist`):** Generates a `Proposal` with SHA-256 `content_hash = sha256(user_ns || constraints || sorted(video_ids))`. Returns `proposal_id` and `content_hash`.
2. **Write Phase (`create_playlist`):** Requires both `proposal_id` and `confirmation_token == content_hash`. Any mismatch aborts with `PROPOSAL_INVALID`. All proposals expire after 30 minutes (`proposal_ttl_seconds`).

**Key properties:**
- State machine: `proposed → confirmed → created/partially_created`, or `proposed → expired`. Once created, re-sending the same call returns idempotent result.
- Cross-user access is blocked (user namespace guard).

## Consequences
- Positive: Cryptographic content binding prevents substitution attacks.
- Negative: 30-minute TTL may frustrate slow users; this is by design.
