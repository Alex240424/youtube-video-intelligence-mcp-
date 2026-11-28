# ADR-013: Local transport and scope

**Status:** Proposed — not yet ratified by the team.

**Date:** 27 November 2026

**Decision owner:** Project team

**Review status:** AI-assisted draft. Actual team decision, issue and reviewed PR are pending.

## Requirements

OPEN-2, OPEN-3, OPEN-11; IF-2, IF-6, NFR-COMPAT, NFR-SCAL.

## Context

Earlier ADR files contain conflicting numbering and different transport decisions. In particular:

- ADR-002 (`docs/adr/002-mcp-transport-and-oauth.md`, dated 20 November 2026) describes stdio as the primary transport and defers HTTP/SSE.
- ADR-003 (`docs/adr/003-mcp-transport-and-oauth.md`, dated 7 November 2026) describes stdio as primary and HTTP/SSE as a secondary transport.
- Other ADR files also use the number ADR-002 for a different decision.

These records must be reviewed together. Their dates and contents do not, by themselves, establish which decisions were formally approved or superseded.

The revised Software Requirements Specification (SRS) remains the authoritative requirements source. OPEN-2, OPEN-3 and OPEN-11 require the relevant engineering and compatibility decisions to be confirmed.

This ADR is a proposed reconciliation of the intended local architecture. It does not claim that the described runtime implementation has been independently verified.

## Proposed decision

The project proposes the following architecture:

1. Use Python 3.12 or later.
2. Use Pydantic and JSON Schema for data validation and tool input contracts.
3. Use the MCP protocol over local standard input/output (stdio), with protocol version `2024-11-05`.
4. Use HTTPX for external HTTP communication.
5. Use separate provider instances where required for live and recorded/test operation.
6. Keep the initial deployment scoped to one authorized local YouTube account.
7. Treat mock concurrency tests as test evidence only, not proof of multi-user deployment or data isolation.
8. Do not include a deployed HTTP/SSE service in the initial proposed scope.

These points remain proposals until reviewed and accepted by the project team.

## Consequences

### Expected benefits

- A simpler local deployment model.
- A clear separation between the MCP interface and external YouTube API access.
- A provider abstraction that supports recorded and fake providers for offline testing.
- A narrower initial security and account-isolation scope.

### Limitations

- A local single-account design does not establish multi-user support.
- HTTP/SSE deployment would require a separate architectural decision.
- OAuth storage, account isolation and concurrency require independent verification.
- The proposed technology choices must remain consistent with the revised SRS and the team's approved decisions.

## Verification status and evidence limitations

The following files were referenced by the original draft:

- `src/yt_mcp/server.py`
- `tests/test_yt_mcp_server.py`
- `docs/evaluation_summary.md`

They are not present as tracked source files in the current repository checkout. Therefore, they cannot currently be used to independently verify the proposed implementation or its test results.

The repository contains `src/.gitkeep` and `tests/.gitkeep`, rather than the referenced application and test modules.

The existence of this ADR is not implementation evidence, a test result or proof of team approval.

## Relationship with earlier ADRs

This ADR does not silently replace or delete historical ADRs.

The project team must:

1. Review the duplicate ADR numbering.
2. Resolve the conflicting HTTP/SSE transport decisions.
3. Confirm the intended Python, validation, testing and provider decisions.
4. Decide whether this proposal should supersede any earlier ADR.
5. Record the actual decision and review outcome before changing its status to Accepted.

Until that review is complete, this ADR remains Proposed.

## References

- Revised Software Requirements Specification, `docs/srs.md`.
- `docs/adr/001-tech-stack-and-test-framework.md`.
- `docs/adr/002-tech-stack-and-test-framework.md`.
- `docs/adr/002-mcp-transport-and-oauth.md`.
- `docs/adr/003-mcp-transport-and-oauth.md`.
- `docs/adr/010-provider-protocol-and-recorded-provider.md`.

Brain reference: `[[canonical-mcp-resource-contract]]`.