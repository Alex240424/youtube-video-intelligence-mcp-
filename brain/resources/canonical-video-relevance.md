---
title: canonical-video-relevance
date: 2026-11-27
authors: [AI assistant]
tags: [technical-research, phase5]
---

# Video relevance and preference signals

**Requirement trace:** FR-1, FR-3, CON-2, NFR-ACC  
**Sources:** src/yt_mcp/services/similar_videos.py; src/yt_mcp/services/recommendation.py; config.toml [similarity], [recommend], [library]; docs/v1_2_release_report.md  
**Review:** AI-authored; team review and issue/PR references pending.

## Summary
FR-1 prioritizes title/tag evidence, with a text floor of 0.12 and weights text 0.75, category 0.075, channel 0.025, duration 0.075 and language 0.075. FR-3 derives preferences from likes, subscriptions and playlist items, not watch history. Collection limits are explicitly reported.

## Verification and limitations
Validate on recorded fixtures and label live rankings separately. Metadata overlap does not prove that the video teaches a concept accurately.

## Related knowledge
[[similarity-techniques]] [[index]]
