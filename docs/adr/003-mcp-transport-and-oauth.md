# ADR-003: MCP Transport Protocols and OAuth Architecture

**Status:** Accepted\
**Date:** 2026-11-07\
**Deciders:** Team\
**AI assistance:** Antigravity (drafting assistance)\
**Requirements Trace:** D-3, OPEN-3, IF-2, IF-6, NFR-SEC-1\
**Distilled Brain Notes:** [[mcp-spec-2024-11-05]], [[oauth-scopes]]

## Context
Model Context Protocol supports multiple transports: standard input/output (stdio) for local desktop and CLI execution, and HTTP with Server-Sent Events (SSE) for remote clients. OAuth 2.0 requires handling authentication tokens, 7-day expiration, and refresh flows.

## Decision
1. **Primary Transport:** **Standard Input/Output (stdio)**.
   - Server runs as a local child process communicating via line-delimited JSON-RPC 2.0 over `stdin` and `stdout`.
   - Logging is strictly restricted to `stderr` or local log files to prevent corrupting the JSON-RPC stream.
2. **Secondary Transport:** **FastAPI HTTP/SSE transport**.
   - Accessible via CLI flag (`--transport http --port 8000`) for network-based clients and integration testing.
3. **OAuth Integration:**
   - Tokens stored securely in a local configuration path ignored by git.
   - When a tool requires authorization (FR-3, FR-4, FR-5), `TokenManager` provides the access token.
   - If token is missing or expired beyond refresh (e.g. 7-day test mode expiry), the server returns error `REAUTH_REQUIRED` with clear re-authorization instructions.

## Consequences
- Positive: Universal compatibility with Claude Desktop, Cursor, Gemini CLI, and automated scripts.
- Negative: stdio process requires robust line-buffering and graceful SIGINT/SIGTERM shutdown.
