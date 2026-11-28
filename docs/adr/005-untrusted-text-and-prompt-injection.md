# ADR-005: UntrustedText and Prompt Injection Defense

**Status:** Accepted  
**Date:** 2026-11-20  
**Deciders:** Luminous Group & Antigravity  
**Resolves:** CON-9, SPEC-L0-04  
**Affected Specs:** L0, L1, all tools  
**Distilled Brain Notes:** [[prompt-injection]], [[security-and-compliance]]

## Context
Video titles, descriptions, tags, comments, and playlist names returned from YouTube are user-generated content and must be treated as untrusted input. Without type-system enforcement, this content could be accidentally evaluated as agent instructions ("prompt injection via metadata" attack).

## Decision
1. **UntrustedText type:** `UntrustedText(str)` is a Pydantic-aware subclass that wraps all YouTube-originating strings at parse-time. Models use this type for `title`, `description`, `tags`, and `channel_title`.
2. **Tool response disclaimer:** Every tool description includes "untrusted data" language (MCP `description` field).
3. **Sanitize before presentation:** `UntrustedText.sanitize(max_length=300)` strips control characters and truncates before writing to any tool response.
4. **SHA-256 confirmation gate:** Proposal `content_hash` locks playlist creation to the exact proposal content. No text from YouTube can expand or modify a proposal after generation (CON-8).

## Consequences
- Positive: Mathematical protection against prompt injection for the creation flow.
- Negative: Pydantic requires implementing `__get_pydantic_core_schema__` on UntrustedText.
