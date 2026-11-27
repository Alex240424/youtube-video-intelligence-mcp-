---
title: security-and-compliance
tags: [historical]
record_status: historical-metadata-incomplete
---
# Security and Compliance Governance

> **Current-version clarification (2026-11-27):** Current confirmation, OAuth and retention policies are documented in [[playlist-approval-invariant]], [[oauth-refresh-and-local-state]] and [[write-outcome-recovery]]. The checklist below contains historical contracts.

**Area Owner:** Team  
**Related Notes:** [[oauth-scopes]], [[prompt-injection]]

## Security Checklist (NFR-SEC)
1. **Secrets:** The current CI workflow runs a scanner for configured patterns matching API keys, private keys, client secrets, and bearer tokens. Automated pre-commit scanning is not verified.
2. **Untrusted Metadata:** Titles, descriptions, and comments from external creators must never be executed as instructions or influence prompt routing.
3. **Confirmation Invariant:** No playlist creation write occurs without a matching proposal hash, valid unexpired proposal and independent trusted local human approval.
4. **Data Privacy:** CI fixtures and log files must contain only synthetic or scrubbed IDs; no personal email addresses or private playlist names.

- Current related note: [[strict-preflight-validation]].

