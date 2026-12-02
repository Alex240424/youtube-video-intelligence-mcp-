---
title: playlist-approval-invariant
date: 2026-11-27
authors: [AI assistant]
tags: [technical-research, phase5]
---

# Playlist approval and ordered content binding

**Requirement trace:** FR-5, CON-8, CON-9, SK-1.3, SK-1.4, NFR-SEC-4  
**Sources:** src/yt_mcp/models/proposal.py (compute_proposal_hash); src/yt_mcp/services/proposal_store.py; src/yt_mcp/services/persistent_proposals.py; src/yt_mcp/approval.py; skills/video-to-playlist/SKILL.md  
**Review:** AI-authored; team review and issue/PR references pending.

## Summary
The proposal hash binds user namespace, constraints and the ordered video ID list using canonical JSON and SHA-256. It is not a secret or proof of human approval. A matching proposal ID and hash plus independent trusted local approval are required for creation. Decline, expiry or invalid constraints prevent writes. Proposal TTL defaults to 1800 seconds.

## Verification and limitations
Canonical fixture tests verify denial, approved creation and idempotency. Earlier user live evidence verified human approval; do not treat fixture approval simulation as a live account write.

## Related knowledge
[[hash-bound-proposals]] [[index]]

- Current related note: [[write-outcome-recovery]].

## Phase 7 source clarification
`approval.py` uses native Tk with read-only JSON preview and exact typed phrase, with cancellation, missing GUI and expiry failing closed. Terminal mode uses the controlling terminal rather than protocol stdin. The local UI is selected by the host environment, never by an MCP argument. Phase 5 live approval is user-attested; the resulting private playlist screenshot is retained outside publication. See docs/architecture.md and ADR-015 (pending human review).
