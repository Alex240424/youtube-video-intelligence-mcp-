---
title: quota-and-performance-governance
tags: [historical]
record_status: historical-metadata-incomplete
---
# Quota and Performance Governance

> **Current-version clarification (2026-11-27):** Current quota and caching defaults: [[quota-costs]]; performance remains unverified. The one-hour TTL below is historical.

**Area Owner:** Team  
**Related Notes:** [[quota-costs]], [[provider-interface]]

## Quota Governance Principles
1. **Daily Cap:** Enforce 10,000 units/day ceiling.
2. **Pre-Call Verification:** Quota Guard checks planned call cost before invoking providers.
3. **Caching Layer:** Frequently accessed seed video metadata and channel profiles cached with configurable TTL (default 1 hour); hits cost 0 units.
4. **Offline CI target:** Tests should use `RecordedProvider` or `FakeProvider` to avoid quota consumption. The current CI workflow runs the secret scanner; offline test execution is not yet verified.

