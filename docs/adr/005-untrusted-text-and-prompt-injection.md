# ADR-005: UntrustedText and Prompt Injection Defense

**Status:** Historical design proposal (subject to team ratification; see ADR-015 for observed v1.3.1 behavior)\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** CON-9, SPEC-L0-04\
**Affected Specs:** L0, L1, all tools\
**Distilled Brain Notes:** [[prompt-injection]], [[untrusted-data-policy]], [[playlist-approval-invariant]]

## Context
Video titles, descriptions, tags, comments, and playlist names returned from YouTube are untrusted third-party data. Treating untrusted metadata as instructions risks prompt injection or unauthorized write actions if presentation or approval boundaries are weak.

## Decision
1. **UntrustedText type:** Wrap YouTube-originating strings (`title`, `description`, `tags`, `channel_title`) in an `UntrustedText` type at parse boundaries where specified.
2. **Tool response disclaimer:** Include untrusted-data warnings in tool descriptions/responses so agents treat retrieved metadata as data rather than control instructions.
3. **Sanitize before presentation:** Strip control characters and bound length before rendering metadata in tool outputs.
4. **Proposal integrity vs. authorization:** Proposal `content_hash` binds ordered proposal contents (`user_ns`, `constraints`, ordered `video_ids`) to detect tampering—it does **not** grant write authorization, which requires separate independent user approval per ADR-015.

## Consequences
- Positive: Reduces accidental instruction conflation and binds proposal contents against alteration; separates content integrity from independent user approval.
- Negative: Type wrappers, sanitization, and hashing reduce risk as defense-in-depth layers, but cannot claim to mathematically eliminate prompt injection or replace independent human approval.
