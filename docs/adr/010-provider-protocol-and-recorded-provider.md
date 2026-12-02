# ADR-010: Provider Protocol, RecordedProvider, and TestMode

**Status:** Accepted\
**Date:** 2026-11-20\
**Deciders:** Luminous Group\
**AI assistance:** Antigravity (drafting assistance)\
**Resolves:** CON-6, CON-7, TQ-5, NFR-TST-2\
**Affected Specs:** L2\
**Distilled Brain Notes:** [[provider-interface]]

## Context
All YouTube calls must go through a single boundary interface (CON-6). PR CI must run 100% offline without consuming quota (CON-7). Tests must run without real network access (TQ-5). We need a stable offline fixture capability.

## Decision
1. **Provider Protocol:** `Provider` protocol with 11 methods covering read and write operations.
2. **RecordedProvider:** Loads from sanitized fixture files (`tests/fixtures/`). No secrets in repo. Maps fixture JSON keys `video_id/channel_id` to `id` using flexible field resolution.
3. **FakeProvider:** Scripted returns and exceptions for unit testing; strict mode available to detect unscripted calls.
4. **YouTubeProvider:** Live HTTP client with retry and circuit breaker; no fallback to scraping.
5. **MemoryCache:** Transparent wrapping of any Provider; maps to RecordedProvider in offline mode.

## Consequences
- 100% offline test execution.
- Clear architectural boundary: services never import from `httpx` or `google-auth`.
