---
title: hash-bound-proposals
tags: [security, proposal-flow, cryptography]
record_status: historical-metadata-incomplete
---

# Hash-Bound Playlist Proposals

> **Current-version clarification (2026-11-27):** The sorted-ID example below is historical, not the canonical implementation. See [[playlist-approval-invariant]]: ordered IDs are bound, and the independent local approval gate is required.

## Overview
Playlist proposals are cryptographically bound by a SHA-256 content hash. This prevents prompt injection from altering the confirmed proposal.

## Hash Construction (SPEC-L1-04)
```
content_hash = SHA256(JSON.dumps({
  "user_ns": <user namespace>,
  "constraints": <plan_playlist constraints dict>,
  "video_ids": sorted(<list of selected video IDs>)
}, sort_keys=True))
```

## Verification Flow
1. `plan_playlist` returns `proposal_id` and `content_hash`.
2. The AI presents the proposal to the user and waits for confirmation.
3. `create_playlist` requires `confirmation_token = content_hash` matching exactly.
4. If the content hash does not match the computed hash of the stored proposal, the write is aborted.

## Security Guarantees
- **Content integrity:** A malicious video title cannot add or remove videos after proposal generation.
- **Cross-user protection:** `user_ns` is part of the hash; proposals are not portable between users.
- **TTL expiry:** Proposals expire after 30 minutes; expired proposals cannot be re-activated.

## Related Concepts
[[prompt-injection]] [[playlist-constraint-satisfaction]] [[security-and-compliance]]

- Current related note: [[playlist-approval-invariant]].
