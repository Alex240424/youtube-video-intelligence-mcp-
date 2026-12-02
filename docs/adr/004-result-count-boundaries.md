# ADR-004: Result Count Boundaries for Discovery Tools

**Status:** Historical accepted record; reference reconciliation proposed\
**Date:** 2026-11-07\
**Deciders:** Team\
**AI assistance:** Antigravity (drafting assistance)\
**Requirements Trace:** D-4, OPEN-5, FR-1.9, FR-2.4, FR-3.5\
**Distilled Brain Notes:** [[similarity-techniques]], [[quota-costs]]

## Context
Tools for finding similar videos (`find_similar_videos`), similar channels (`find_similar_channels`), and user recommendations (`recommend_videos`) must specify reasonable default result counts and upper limits to balance usefulness against quota consumption and response latency.

## Historical decision (not current defaults)
1. **Default Result Count:** **10 items**. Provides a comprehensive yet focused list for conversational AI presentation.
2. **Maximum Allowable Count:** **50 items**. Matches the standard YouTube Data API single-page limit, avoiding expensive multi-page paging calls unless specifically required.
3. **Minimum Allowable Count:** **1 item**.
4. **Validation:** Parameter `limit` is validated in `InputValidator`: $1 \le \text{limit} \le 50$. Any out-of-range value triggers `VALIDATION_ERROR` naming the field.

## Historical consequences
- Positive: Predictable quota usage per request; protects against client requests demanding thousands of items.
- Negative: Users wanting >50 items must issue subsequent queries.

## Reference reconciliation — Task 2c (2026-11-28)

The preceding decision is retained as historical evidence, not the current
reference contract. The proposed canonical policy in ADR-014 and OPEN-5 is:

| Tool | Parameter | Default | Minimum | Maximum |
|---|---|---:|---:|---:|
| `find_similar_videos` | `max_results` | 10 | 1 | 25 |
| `find_similar_channels` | `max_results` | 10 | 1 | 25 |
| `recommend_videos` | `max_results` | 10 | 1 | 25 |

JSON Schema and the registry reject invalid values with `INVALID_INPUT`
and the offending field. The registry additionally requires a genuine
integer (not a Boolean or float). The service returns at most the requested
number; empty or short lists are permitted. An API page size is not an MCP
result limit, and result limits alone do not guarantee a fixed quota cost.
Do not promise automatic pagination or filler results.

Evidence: `config.toml` (`[results]`), `src/yt_mcp/tools/definitions.py`,
`src/yt_mcp/tools/registry.py`, and the three discovery/recommendation
services. Verify limits 1 and 25, omitted default, invalid 0/26 and invalid
numeric types in integrated tests. See `007-tfidf-multi-signal-similarity.md`
and `014-canonical-metadata-relevance-and-bounded-discovery.md`.

Reference source inspected; team ratification and integrated test evidence
remain pending. Issue #25.
