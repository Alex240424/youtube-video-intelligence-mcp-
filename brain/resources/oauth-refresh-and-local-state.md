---
title: oauth-refresh-and-local-state
date: 2026-11-27
authors: [ChatGPT]
tags: [security, oauth, authentication]
---
# OAuth Refresh and Local State

**Requirement Trace:** FR-3, FR-4, FR-5, CON-4, CON-10, NFR-SEC-1, NFR-SEC-2

**Evidence Status:** Google OAuth behaviour below is checked against official documentation. Current project implementation remains unverified.

## 1. Purpose

Document OAuth scope requirements, token lifecycle expectations and local credential storage requirements.

## 2. Scope Selection and Minimization

The historical project design distinguishes between:

- **Read operations:** `https://www.googleapis.com/auth/youtube.readonly`
- **Write operations:** `https://www.googleapis.com/auth/youtube`

The `youtube.readonly` scope permits viewing YouTube account information and is not sufficient for playlist creation.

Google documents that `playlists.insert` accepts these scopes:

- `https://www.googleapis.com/auth/youtube`
- `https://www.googleapis.com/auth/youtube.force-ssl`
- `https://www.googleapis.com/auth/youtubepartner`

The `youtube` scope permits management of the YouTube account. The `youtube.force-ssl` scope also permits sensitive operations involving videos, ratings, comments and captions. Scope selection must therefore be based on the actual required operations, not simply on the assumption that one write scope is narrowly privileged.

Write authorization should be requested only when required by a user-confirmed operation.

## 3. Token Lifecycle

Google documents that refresh tokens may stop working for several reasons, including:

- The user revokes application access.
- The refresh token has not been used for six months.
- The user exceeds the refresh-token limit.
- Time-based access expires.
- Other account or administrator policies invalidate access.

**Seven-day Testing-mode expiry:** A Google Cloud project configured with an external user type and a publishing status of Testing receives refresh tokens that expire after seven days, except when the requested scopes are limited to basic identity scopes such as name, email and profile.

This seven-day rule must not be generalized to every OAuth application.

The project design requires:

1. An `invalid_grant` response or an expired token without refresh capability to produce the structured domain error `REAUTH_REQUIRED`.
2. Authentication failures not to cause an unbounded retry loop.
3. Reauthorization to be requested when the application can no longer refresh credentials.

These are project requirements; their implementation remains unverified.

## 4. Local Credential Storage

- OAuth tokens and client secrets must never be committed to Git.
- Credentials must not be stored in public project directories.
- The historical design suggests OS-specific local configuration storage, such as `%APPDATA%/youtube_mcp/tokens.json`, or appropriately ignored environment variables.
- Credentials must never be pasted into AI chats or exposed in project documentation.
- Refresh tokens should be stored securely and protected from unauthorized access.

The suggested local path is a historical design example, not a verified current implementation location.

## 5. Security Requirements

- Request the narrowest scope that supports the required functionality.
- Request write authorization only when needed.
- Handle reauthorization requirements explicitly.
- Avoid unbounded retries on authentication failure.
- Keep tokens and client secrets outside version control.
- Do not assume that successful initial authentication guarantees indefinite refresh-token validity.

## 6. Verification Limitations

The current repository does not contain the OAuth provider and authentication implementation needed to verify:

- Authorization URL construction and requested scopes.
- Refresh-token acquisition and automatic refresh.
- Secure token persistence.
- Token rotation and revocation handling.
- `invalid_grant` mapping to `REAUTH_REQUIRED`.
- Retry limits and reauthorization behaviour.

These behaviours must be verified against implementation code and tests before being described as implemented.

## 7. Official References

1. Google OAuth 2.0: Refresh token expiration
   https://developers.google.com/identity/protocols/oauth2

2. YouTube Data API: Implement authorization
   https://developers.google.com/youtube/data/guides/authentication

3. YouTube Data API: Playlists.insert
   https://developers.google.com/youtube/data/reference/rest/v3/playlists/insert

4. Google OAuth 2.0: Web server applications and offline access
   https://developers.google.com/identity/protocols/oauth2/web-server

## Related Notes

[[oauth-scopes]]
[[quota-costs]]
[[security-and-compliance]]
[[playlist-approval-invariant]]
