# ADR-004: Least-Privilege OAuth Scope Selection

**Status:** Accepted
**Date:** 2026-11-20
**Deciders:** Luminous Group & Antigravity
**Resolves:** OPEN-11, OPEN-12
**Affected Specs:** L3, CON-6
**Distilled Brain Notes:** [[oauth-scopes]], [[oauth-refresh-and-local-state]]

## Context

YouTube Data API v3 supports API-key access for public data and OAuth 2.0
authorization for operations involving a user's private account data.

OAuth scopes must be selected according to the operations required.
Requesting broader permissions than necessary increases the user's
consent and security exposure.

The historical project design distinguishes read authorization from
write authorization. The revised research clarifies that the exact
scope used by the current application cannot be verified from this
repository checkout.

## Decision

### 1. Read authorization

The historical read scope is:

`https://www.googleapis.com/auth/youtube.readonly`

It is intended for authorized read operations, including:

- Listing liked videos.
- Listing subscriptions.
- Listing the user's own playlists.
- Retrieving the user's own channel information.

### 2. Write authorization

The historical project design uses:

`https://www.googleapis.com/auth/youtube`

for playlist creation and playlist-item insertion.

Google documents that `playlists.insert` accepts the following scopes:

- `https://www.googleapis.com/auth/youtube`
- `https://www.googleapis.com/auth/youtube.force-ssl`
- `https://www.googleapis.com/auth/youtubepartner`

The availability of `youtube.force-ssl` does not establish that it is
the narrowest scope for this project's complete set of operations.
It also grants access to other sensitive YouTube operations.

The project must select its write scope based on the complete required
operation set and Google's current scope documentation.

### 3. Authorization boundary

- Write authorization should be requested only when a user-confirmed
  operation requires it.
- The historical CLI design separates authentication from MCP tool
  execution.
- The broader `youtube` scope must not be requested by default for
  read-only workflows.
- Missing or invalid authorization should lead to an explicit
  reauthorization path rather than an unbounded retry loop.

These are documented design decisions and requirements. Their current
runtime implementation is unverified.

## Consequences

- Read-only workflows can use a dedicated read scope.
- Write permissions are separated from ordinary read access.
- Users should be asked for write authorization only when required.
- The exact current OAuth scope configuration must be checked against
  implementation code before claiming it is implemented.

## Verification Limitations

The current repository checkout does not contain the OAuth provider
or authentication implementation.

The following remain unverified:

- The scopes actually requested by the application.
- Authorization URL construction and consent handling.
- Token acquisition, refresh and persistence.
- Whether write authorization is requested only when required.
- Mapping of invalid or expired credentials to `REAUTH_REQUIRED`.
- Retry limits and reauthorization behaviour.

The seven-day refresh-token expiry rule applies conditionally to
external Google OAuth applications in Testing status when requesting
scopes beyond basic identity scopes. It must not be generalized to
every OAuth application.

## References

Official documentation:

- https://developers.google.com/identity/protocols/oauth2
- https://developers.google.com/youtube/data/guides/authentication
- https://developers.google.com/youtube/data/reference/rest/v3/playlists/insert
- https://developers.google.com/identity/protocols/oauth2/web-server

Project evidence:

- `brain/resources/oauth-scopes.md`
- `brain/resources/oauth-refresh-and-local-state.md`
- `docs/srs.md`

Implementation status: unverified in the current repository checkout.
