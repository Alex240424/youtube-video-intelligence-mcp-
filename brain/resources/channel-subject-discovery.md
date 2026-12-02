---
title: channel-subject-discovery
date: 2026-11-27
authors: [AI assistant]
tags: [technical-research, phase5]
---

# Subject-aware channel discovery

**Requirement trace:** FR-2, NFR-ACC, TR-7  
**Sources:** src/yt_mcp/services/similar_channels.py (document, discover, rank); src/yt_mcp/core/channel_subjects.py; config.toml [channels]; docs/v1_3_release_report.md  
**Review:** AI-authored; team review and issue/PR references pending.

## Summary
FR-2 fetches up to 150 seed uploads and samples 45; candidate sampling is bounded at 20 channels, 15 videos per channel from a window of 50. It uses title-supported subjects, brand filtering and independent upload evidence. When classified subjects exist, text similarity combines 65% lexical and 35% subject similarity; otherwise it uses lexical evidence. Up to four discovery searches are allowed.

## Verification and limitations
Two v1.3 user-reported live runs yielded 4/5 and 4/4 clearly topical results under manual assessment. Misclassification, generic topic labels and sampling bias remain; these two seeds are not a general benchmark.

## Related knowledge
[[similarity-techniques]] [[index]]
