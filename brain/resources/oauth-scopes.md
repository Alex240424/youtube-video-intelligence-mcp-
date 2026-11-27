---
title: oauth-scopes
tags: [historical]
record_status: historical-metadata-incomplete
---
# Google OAuth 2.0 Scopes and Token Lifecycle

> **Current-version clarification (2026-11-27):** The scope and storage examples below describe an earlier design. For current scope (youtube.force-ssl), refresh and storage use [[oauth-refresh-and-local-state]].

**Requirement Trace:** FR-3, FR-4, FR-5, CON-4, NFR-SEC-1  
**Related Notes:** [[provider-interface]], [[youtube-signup-required]]

## Scope Minimization Principle (Least Privilege)
To comply with `NFR-SEC-1`, the system requests only the scopes strictly necessary for the requested operation:
- **Read Operations (FR-3, FR-4):**
  - Scope: `https://www.googleapis.com/auth/youtube.readonly`
  - Allows reading user's liked videos, subscriptions, playlists, and channel details.
- **Write Operations (FR-5):**
  - Scope: `https://www.googleapis.com/auth/youtube`
  - Requested strictly on demand when user confirms a playlist creation request.

## OAuth in Testing Mode (7-Day Expiry)
Under Google Cloud OAuth consent in "Testing" mode:
- Refresh tokens expire automatically after **7 days** (`CON-4`).
- Upon receiving `invalid_grant` or detecting token expiration without refresh capability, the system must emit structured domain error `REAUTH_REQUIRED`.
- The system must never enter an unbounded retry storm upon token expiration.

## Secure Storage (CON-10, NFR-SEC-2)
- Tokens and client secrets must never be committed to git or stored in public project directories.
- Stored in local OS-specific configuration directories (e.g. `%APPDATA%/youtube_mcp/tokens.json`) or environment variables ignored by `.gitignore`.

- Current related note: [[oauth-refresh-and-local-state]].
