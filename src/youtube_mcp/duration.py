"""ISO 8601 Duration Parser according to DR-6 and TQ-1 (Task T-11)."""

from __future__ import annotations

import re
from typing import Optional

# ISO 8601 pattern for YouTube durations: P[n]DT[n]H[n]M[n]S or PT[n]H[n]M[n]S
ISO_DURATION_REGEX = re.compile(
    r"^P(?:(?P<days>\d{1,4})D)?(?:T(?:(?P<hours>\d{1,4})H)?(?:(?P<minutes>\d{1,4})M)?(?:(?P<seconds>\d{1,4})S)?)?$"
)


class DurationParseError(ValueError):
    """Raised when an ISO 8601 duration string cannot be parsed."""
    pass


def parse_duration_seconds(val: Optional[str]) -> Optional[int]:
    """Parse an ISO 8601 duration string into integer seconds (DR-6).

    Returns:
        int: Duration in seconds if valid and positive.
        None: If empty, None, or zero duration (live streams/unknown).

    Raises:
        DurationParseError: If the string is malformed or unparseable.
    """
    if val is None:
        return None

    s = val.strip()
    if not s:
        return None

    # Handle PT0S, P0D, PT0M
    if s in ("PT0S", "P0D", "PT0M", "PT0H"):
        return None

    match = ISO_DURATION_REGEX.match(s)
    # Must have matched and cannot be bare "P" or "PT"
    if not match or s in ("P", "PT"):
        raise DurationParseError(f"Malformed ISO 8601 duration: '{val}'")

    groups = match.groupdict()
    days = int(groups.get("days") or 0)
    hours = int(groups.get("hours") or 0)
    minutes = int(groups.get("minutes") or 0)
    seconds = int(groups.get("seconds") or 0)

    total = days * 86400 + hours * 3600 + minutes * 60 + seconds
    if total <= 0:
        return None

    return total
