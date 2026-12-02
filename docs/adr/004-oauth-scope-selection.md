# ADR-004: Least-Privilege OAuth Scope Selection

**Status:** Accepted\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** OPEN-11, OPEN-12\
**Affected Specs:** L3, CON-6\
**Distilled Brain Notes:** [[oauth-scopes]], [[oauth-refresh-and-local-state]]

## Context

YouTube Data API v3 supports API-key access for public data and OAuth 2.0
authorization for operations involving a user's private account data.

OAuth scopes must be selected according to the operations required.
Requesting broader permissions than necessary increases the user's
consent and security exposure.

The historical project design records `youtube.readonly` for read access
and `youtube` for playlist write access. Inspection of the reviewer-identified
v1.3.1 reference runtime establishes a more specific current configuration:
`youtube.readonly` for ordinary authorized reads and `youtube.force-ssl`
when explicit playlist write permission is requested.

The historical `youtube` scope is retained here for traceability; it is
not the write scope selected by the inspected reference configuration.

## Decision

### 1. Read authorization

The reference runtime defines:

`https://www.googleapis.com/auth/youtube.readonly`

as `READ_SCOPE` in:

- `src/yt_mcp/auth/scope_manager.py`

The reference CLI requests this scope by default when `--write` is not
specified.

It supports authorized read operations that require account access,
including the reference tool mappings for:

- `recommend_videos`
- `analyze_engagement`

Other account-related provider operations are subject to their individual
tool scope mappings.

### 2. Write authorization

The reference runtime defines:

`https://www.googleapis.com/auth/youtube.force-ssl`

as `WRITE_SCOPE` in:

- `src/yt_mcp/auth/scope_manager.py`

The reference CLI selects this scope only when the explicit `--write`
option is supplied:

- `src/yt_mcp/auth/cli.py`

The inspected tool scope mapping requires write authorization for
`create_playlist`.

The historical project scope:

`https://www.googleapis.com/auth/youtube`

is retained as a historical design choice, not as the current
`WRITE_SCOPE` in the inspected reference runtime.

Google documentation lists multiple accepted scopes for playlist
insertion. The reference implementation's use of `youtube.force-ssl`
is an implementation finding; this ADR does not claim it is the
narrowest possible scope across every YouTube API operation.

### 3. Authorization boundary

- Read authorization is requested by default.
- Write authorization is requested through the explicit `--write` option.
- The CLI uses Google's installed-application OAuth flow and a local
  browser loopback callback.
- The reference CLI stores authorization outside the project repository.
- The CLI advises restarting the server after authorization.
- Automatic token refresh is attempted when the stored token is expired
  and the required refresh information is available.

### 4. Expired authorization and reauthorization

The reference runtime uses the structured error code:

`AUTH_EXPIRED`

Relevant implementation paths:

- `src/yt_mcp/auth/refresh.py`
- `src/yt_mcp/auth/cli.py`
- `src/yt_mcp/models/envelope.py`
- `src/yt_mcp/providers/live.py`
- `src/yt_mcp/tools/registry.py`

The refresh implementation checks the stored session and granted scopes.
It attempts automatic refresh when possible. Missing refresh credentials,
changed authorization state, rejected refresh requests, or other refresh
failures produce an `AUTH_EXPIRED` error.

The error envelope provides a reauthorization next step using:

`python -m yt_mcp.auth.cli --client-secrets PATH`

`AUTH_EXPIRED` is non-retryable by default. The user must reauthorize
rather than relying on an unbounded automatic retry loop.

An HTTP 401 from the live provider is also mapped to `AUTH_EXPIRED`.
The inspected implementation does not establish an unconditional
refresh-and-retry cycle after every HTTP 401.

The seven-day refresh-token expiry rule applies conditionally to
external Google OAuth applications in Testing status when requesting
scopes beyond basic identity scopes. It must not be generalized to
every OAuth application.

## Consequences

- Read-only workflows use a dedicated read scope.
- Playlist write permission is requested explicitly.
- The historical `youtube` scope remains documented for traceability
  without being misrepresented as the reference runtime's write scope.
- Expired or invalid authorization has a structured reauthorization path.
- Reference-runtime verification is distinguished from verification
  of the integrated team repository.

## Verification Evidence and Limitations

The following behaviour was inspected in the reviewer-identified
v1.3.1 reference source tree:

| Behaviour | Reference source |
|---|---|
| Read and write scope constants | `src/yt_mcp/auth/scope_manager.py` |
| Default read scope and explicit `--write` selection | `src/yt_mcp/auth/cli.py` |
| Token refresh and `AUTH_EXPIRED` failures | `src/yt_mcp/auth/refresh.py` |
| Error code and default next steps | `src/yt_mcp/models/envelope.py` |
| Expired-token handling and HTTP error mapping | `src/yt_mcp/providers/live.py` |
| Structured error conversion | `src/yt_mcp/tools/registry.py` |

This evidence verifies the inspected reference source tree. It does not,
by itself, prove that the same implementation is present or operational
in the integrated team repository.

The following still require independent verification in the integrated
repository:

- Scope configuration and CLI behaviour.
- Token acquisition, refresh and persistence.
- Runtime error mapping and reauthorization behaviour.
- Relevant automated tests and CI evidence.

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

Reference implementation evidence:

- `src/yt_mcp/auth/scope_manager.py`
- `src/yt_mcp/auth/cli.py`
- `src/yt_mcp/auth/refresh.py`
- `src/yt_mcp/models/envelope.py`
- `src/yt_mcp/providers/live.py`
- `src/yt_mcp/tools/registry.py`
