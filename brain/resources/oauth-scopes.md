---
title: oauth-scopes
tags: [historical]
record_status: historical-metadata-incomplete
---
# Google OAuth 2.0 Scopes and Token Lifecycle

> **Research update (2026-11-28):** This note preserves the historical project scope design and clarifies Google's documented OAuth behaviour. Refer to [[oauth-refresh-and-local-state]] for the expanded token lifecycle and security review.

**Requirement Trace:** FR-3, FR-4, FR-5, CON-4, NFR-SEC-1

**Related Notes:** [[provider-interface]], [[youtube-signup-required]], [[oauth-refresh-and-local-state]]

## 1. Scope Minimization Principle (Least Privilege)

To comply with `NFR-SEC-1`, the system should request only the scopes necessary for the requested operation.

The historical project design distinguishes between:

- **Read operations (FR-3, FR-4):**
  - Scope: `https://www.googleapis.com/auth/youtube.readonly`
  - Used for reading authorized YouTube account information.

- **Write operations (FR-5):**
  - Historical scope: `https://www.googleapis.com/auth/youtube`
  - Requested on demand when the user confirms a playlist creation request.

Google documents that `playlists.insert` accepts the following scopes:

- `https://www.googleapis.com/auth/youtube`
- `https://www.googleapis.com/auth/youtube.force-ssl`
- `https://www.googleapis.com/auth/youtubepartner`

The `youtube.force-ssl` scope also grants access to other sensitive YouTube operations. It should not automatically be treated as the narrowest scope for playlist creation.

The exact scope requested by the current application remains unverified because its OAuth implementation is absent from the current checkout.

## 2. OAuth in Testing Mode and Refresh-Token Expiry

The seven-day expiry rule is conditional, not universal.

For an external Google OAuth application whose publishing status is Testing, refresh tokens generally expire after seven days when requesting scopes beyond basic identity scopes such as name, email and profile.

Other reasons a refresh token may stop working include:

- User revocation of application access.
- Six months of token inactivity.
- Refresh-token limits.
- Account or administrator policy changes.

The project design requires:

- An `invalid_grant` response or an expired token without refresh capability to produce the structured domain error `REAUTH_REQUIRED`.
- The application not to enter an unbounded retry loop.
- Reauthorization when credentials can no longer be refreshed.

These are project requirements; current implementation remains unverified.

## 3. Secure Storage (CON-10, NFR-SEC-2)

- Tokens and client secrets must never be committed to Git.
- Credentials must not be stored in public project directories.
- The historical design suggests local OS-specific configuration storage, such as `%APPDATA%/youtube_mcp/tokens.json`, or appropriately ignored environment variables.
- Credentials must never be pasted into AI chats or exposed in project documentation.

The example path is a historical design suggestion, not a verified current storage location.

## 4. Verification Limitations

The current repository does not contain the OAuth provider or authentication implementation needed to verify:

- The scopes actually requested by the application.
- Authorization and consent handling.
- Refresh-token acquisition and renewal.
- Secure credential persistence.
- Reauthorization and retry behaviour.

Do not treat historical design descriptions as proof of implemented functionality.

## 5. Official References

1. Google OAuth 2.0 documentation:
   https://developers.google.com/identity/protocols/oauth2

2. YouTube Data API authentication:
   https://developers.google.com/youtube/data/guides/authentication

3. YouTube Data API `playlists.insert`:
   https://developers.google.com/youtube/data/reference/rest/v3/playlists/insert

## Related Notes

[[oauth-refresh-and-local-state]]
[[quota-costs]]
[[provider-interface]]
[[youtube-signup-required]]
