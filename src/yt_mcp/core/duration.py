"""ISO 8601 duration parser conforming to SPEC-L4-02 and DR-6."""

from __future__ import annotations

import re

# Grammar: P[nD][T[nH][nM][nS]]
DURATION_REGEX = re.compile(
    r"^P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
)


def parse_duration(iso: str | None) -> int | None:
    """Parse ISO 8601 duration string into integer seconds.
    
    Returns None for missing, empty, unknown, PT0S, P0D, or malformed strings.
    Never raises an exception (SPEC-L4-02).
    """
    if not iso or not isinstance(iso, str):
        return None

    iso = iso.strip()
    if not iso or iso in ("PT0S", "P0D", "P0DT0S", "PT"):
        return None

    match = DURATION_REGEX.match(iso)
    if not match:
        return None

    days = int(match.group("days") or 0)
    hours = int(match.group("hours") or 0)
    minutes = int(match.group("minutes") or 0)
    seconds = int(match.group("seconds") or 0)

    total = days * 86400 + hours * 3600 + minutes * 60 + seconds
    if total <= 0:
        return None

    return total
