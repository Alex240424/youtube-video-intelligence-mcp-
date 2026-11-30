# Implementation Boundaries and Compatibility

## 1. Purpose

This document clarifies the responsibilities of the two Python packages in
the YouTube Video Intelligence MCP Server repository:

- `yt_mcp`
- `youtube_mcp`

The packages coexist for different purposes. They should not be treated as
two interchangeable implementations with guaranteed feature parity.

## 2. Canonical Implementation: `yt_mcp`

The `src/yt_mcp/` package is the canonical implementation.

It is the implementation exposed by the installed command-line entry point:

    [project.scripts]
    youtube-mcp = "yt_mcp.server:main"

New development, production-facing behavior, and architectural changes
should target `yt_mcp`.

Its responsibilities include:

- MCP server initialization and protocol handling.
- Tool definitions and centralized argument validation.
- Provider integration, including live and recorded providers.
- Authentication and token management.
- Quota management.
- Playlist planning and approval.
- Persistent proposal and quota storage.

### Persistent state

The canonical server uses SQLite-backed services:

- `PersistentProposalStore` stores proposal state.
- `PersistentQuotaGuard` stores quota accounting state.

The server initializes these services under the user's configuration
directory, including:

- `~/.config/yt_mcp/quota.sqlite3`
- `~/.config/yt_mcp/proposals/<namespace>.sqlite3`

This allows canonical proposal and quota state to survive process restarts.

The exact storage paths are implementation defaults and may be affected by
the runtime configuration or platform-specific home directory.

## 3. Legacy Implementation: `youtube_mcp`

The `src/youtube_mcp/` package is retained as a legacy compatibility
implementation.

It contains an earlier implementation of the MCP server, tool registry,
provider interface, quota handling, and playlist proposal workflow.

Its intended role is to support existing imports, legacy tests, and
compatibility with code that still uses the older package structure.

It is not the canonical runtime for the installed `youtube-mcp` command.

### Compatibility expectations

The legacy package is retained, but it does not have a guarantee of complete
feature parity with `yt_mcp`.

New features, architectural improvements, and production-facing behavior
should be implemented in `yt_mcp` first.

Changes to the legacy package should focus on correctness, safety, and
preserving the behavior required by its existing compatibility surface.

The legacy package should not be used as the basis for new application
development.

## 4. Legacy Server Provider Default

The legacy server's `MCPServer` constructor uses:

    p = provider or RecordedProvider()

Therefore, creating `MCPServer()` without supplying a provider selects
`RecordedProvider`.

The standalone legacy server is consequently suitable for deterministic
offline demonstrations and testing. It does not select a live YouTube
provider automatically.

The constructor accepts an explicitly supplied `VideoDataProvider`, so
programmatic callers can inject another provider.

The installed `youtube-mcp` command does not launch this legacy server.
It launches `yt_mcp.server:main`.

## 5. Legacy ProposalStore Persistence Limitation

The legacy `youtube_mcp.proposal_store.ProposalStore` stores proposal and
claim state in process memory.

Its internal state uses in-memory data structures protected by a thread
lock. It does not write proposal state to a persistent database.

Consequences:

- Proposals are lost when the legacy server process exits.
- Claimed-write state is also lost on process restart.
- A proposal created before a restart cannot be recovered from this store.

This is an accepted limitation of the legacy implementation.

Restart recovery and durable proposal storage should use the canonical
`yt_mcp` implementation and its SQLite-backed `PersistentProposalStore`.

## 6. Validation Behavior

The legacy tool registry validates incoming arguments against the advertised
JSON Schema before invoking a handler.

Validation covers:

- Missing required properties.
- Incorrect property types.
- Invalid enum values.
- Unexpected properties where the schema disallows them.

Validation failures are returned as structured tool errors.

The canonical registry also performs centralized JSON Schema validation.
Both implementations therefore enforce argument validation at their
respective dispatch boundaries.

## 7. Development Guidelines

| Area | Canonical `yt_mcp` | Legacy `youtube_mcp` |
|---|---|---|
| Installed CLI entry point | Yes | No |
| New feature development | Primary target | Not recommended |
| MCP server implementation | Canonical | Legacy compatibility |
| Provider integration | Canonical provider layer | Legacy provider interface |
| Proposal persistence | SQLite-backed | In-memory |
| Quota persistence | SQLite-backed | Legacy quota implementation |
| Argument validation | Centralized JSON Schema validation | Centralized JSON Schema validation |
| Restart recovery | Persistent proposal and quota services | Not provided by in-memory ProposalStore |

### Rules for future changes

1. Implement new features in `yt_mcp`.
2. Do not assume the two packages have identical APIs or behavior.
3. Preserve legacy behavior where required by existing tests and compatibility.
4. Add tests when changing either implementation.
5. Do not direct production users to the legacy standalone server.
6. Use the canonical server when durable proposal and quota state is required.

## 8. Summary

`yt_mcp` is the canonical implementation and the target for future
development.

`youtube_mcp` is retained as a legacy compatibility implementation.
Its standalone server defaults to recorded data, and its proposal store
does not provide restart recovery.

The two packages coexist intentionally, but the canonical implementation
is the authoritative application runtime.
