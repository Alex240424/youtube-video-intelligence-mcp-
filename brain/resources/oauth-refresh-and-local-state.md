---
title: oauth-refresh-and-local-state
date: 2026-11-27
authors: [ChatGPT]
tags: [security, oauth, authentication]
---

# OAuth Refresh and Local State

**Requirement Trace:** FR-3, FR-4, FR-5, CON-4, CON-10, NFR-SEC-1, NFR-SEC-2  
**Source:** `brain/resources/oauth-scopes.md`  
**Evidence Status:** Historical design requirements; current implementation verification pending.

## Purpose

Document the project's OAuth scope requirements, token lifecycle expectations and local credential storage requirements.

## Scope Minimization

The historical OAuth design distinguishes between:

- **Read operations:** `https://www.googleapis.com/auth/youtube.readonly`
- **Write operations:** `https://www.googleapis.com/auth/youtube`

Write authorization must be requested only when required for a user-confirmed playlist creation operation.

The current scope policy must be checked against the implementation before treating these historical examples as authoritative.

## Token Lifecycle

The historical design records the following behavior for Google OAuth consent in Testing mode:

1. Refresh tokens expire automatically after seven days.
2. An `invalid_grant` response or an expired token without refresh capability must produce the structured domain error `REAUTH_REQUIRED`.
3. Token expiration must not cause an unbounded retry loop.

Whether automatic refresh is implemented, and how refresh failures are handled in the current code, remains to be verified.

## Local Credential Storage

- OAuth tokens and client secrets must never be committed to Git.
- Credentials must not be stored in public project directories.
- The historical design suggests OS-specific local configuration storage, such as `%APPDATA%/youtube_mcp/tokens.json`, or appropriately ignored environment variables.
- Credentials must never be pasted into AI chats or exposed in project documentation.

## Security Requirements

- Apply least-privilege OAuth scopes.
- Request write authorization only when needed.
- Handle reauthorization requirements explicitly.
- Avoid unbounded retries on authentication failure.
- Keep tokens and client secrets outside version control.

## Related Notes

[[oauth-scopes]] [[security-and-compliance]] [[playlist-approval-invariant]]

## Verification Limitations

This note summarizes the existing OAuth design documentation. It does not establish that token refresh, secure persistence, token rotation or automatic reauthorization has been implemented. Verify these behaviors against the provider and authentication code and their tests.
