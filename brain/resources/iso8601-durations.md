---
title: iso8601-durations
tags: [historical]
record_status: historical-metadata-incomplete
---
# ISO 8601 Duration Parsing for YouTube API

**Requirement Trace:** DR-6, TQ-1, FR-5.2  
**Related Notes:** [[playlist-constraint-satisfaction]]

## Format Specification
The YouTube Data API v3 returns video duration in ISO 8601 duration format:
`P[n]Y[n]M[n]DT[n]H[n]M[n]S` or `PT[n]H[n]M[n]S`.

Common forms:
- `PT1H2M3S` = $1 \times 3600 + 2 \times 60 + 3 = 3723$ seconds
- `PT15M` = $15 \times 60 = 900$ seconds
- `PT45S` = $45$ seconds
- `PT2H` = $7200$ seconds
- `P1DT2H` = $1 \times 86400 + 2 \times 3600 = 93600$ seconds

## Special & Edge Cases
- **Zero / Live Stream:** `PT0S`, `P0D`, or empty string indicates a live stream, unfinalized stream, or zero duration. In this case, duration is marked `unknown` (or `None`), and such videos are strictly excluded from timed playlist calculation.
- **Malformed Inputs:** Strings like `"abc"`, `"PT"`, `"-PT5M"` must raise a parse error, which the provider maps to a data-quality skip rather than a system crash.
- **Regex Specification:**
  ```python
  ISO_REGEX = re.compile(
      r"^P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
  )
  ```
