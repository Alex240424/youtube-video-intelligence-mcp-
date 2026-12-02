---
title: write-outcome-recovery
date: 2026-11-27
authors: [AI assistant]
tags: [technical-research, phase5]
---

# Durable write outcome and retention

**Requirement trace:** FR-5.10, NFR-REL-3, NFR-REL-6, NFR-SEC, DR  
**Sources:** src/yt_mcp/services/persistent_proposals.py; src/yt_mcp/tools/registry.py; src/yt_mcp/models/proposal.py (write_receipt); docs/v1_3_1_phase4_report.md  
**Review:** AI-authored; team review and issue/PR references pending.

## Summary
Persist write progress before each non-idempotent API operation; distinguish confirmed additions, failures, unknown and not attempted items. Never automatically replay uncertain writes. Read retained receipts through analyze_playlist; inspect YouTube manually if reconciliation is required. Expired unused proposals are removed during activity; completed receipts and old quota records use a 30-day retention policy; unresolved writes are preserved.

## Verification and limitations
The 30-day policy is an engineering decision, not an SRS duration. Phase 4 mocked and recorded tests cover uncertain insertions, old receipts and retention. No intentional live network disruption is required.

## Related knowledge
[[playlist-approval-invariant]] [[index]]

## Phase 7 source clarification
`PersistentProposalStore` uses a transactional SQLite `claimed` flag. `get_and_validate` recomputes ordered hash, checks namespace and expiry (completed receipts may be read idempotently); `ensure_claim_available` and `claim_write` reject claimed or partial IDs. New proposal IDs are not automatically deduplicated against unresolved previous writes. Operator must reconcile the real account before another proposal. Completed receipts may return without another write; `forget_reconciled` is local maintenance only, not an MCP tool. See docs/data_models.md and ADR-015.
