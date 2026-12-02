# ADR-002: MCP Transport Protocols and OAuth Architecture

**Status:** Accepted\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** OPEN-3, IF-6\
**Affected Specs:** L3, L6\
**Distilled Brain Notes:** [[mcp-spec-2024-11-05]], [[oauth-scopes]]

## Context
MCP supports stdio and SSE/HTTP transports. Furthermore, YouTube user data access requires OAuth 2.0 authorization. We must decide the transport mechanism and how OAuth is handled safely in local environments.

## Decision
1. **Transport:** Standard input/output (`stdio`) transport first (`yt-mcp serve`). All logs are routed strictly to `stderr` to ensure stdout carries only pristine JSON-RPC 2.0 frames.
2. **OAuth Flow:** Loopback installed-app flow with PKCE executed via dedicated CLI commands (`yt-mcp auth` and `yt-mcp auth --write`). Auth is never an MCP tool to prevent exposure to untrusted model autonomy.
3. **HTTP Adapter:** Optional FastAPI/SSE adapter deferred to post-review.

## Consequences
- Clean compatibility with MCP hosts (Claude Desktop, Antigravity IDE, Cursor).
- Smallest possible attack surface; no open local listening ports required for basic stdio operation.
