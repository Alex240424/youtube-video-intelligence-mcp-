"""Input validator pure functions implementing FR-0.1, FR-1.1, FR-2.1 (Task T-10)."""

from __future__ import annotations

import re
from typing import Any, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from youtube_mcp.models import DomainError, ErrorCode, PlaylistConstraints

VIDEO_ID_REGEX = re.compile(r"^[a-zA-Z0-9_-]{11}$")
CHANNEL_ID_REGEX = re.compile(r"^UC[a-zA-Z0-9_-]{22}$")
HANDLE_REGEX = re.compile(r"^@?[a-zA-Z0-9_.-]{3,30}$")

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
}
YOUTUBE_SHORT_HOSTS = {
    "youtu.be",
    "www.youtu.be",
}


def parse_video_ref(val: Any) -> str:
    """Validate and normalise video URL, short URL, or 11-char ID into an 11-char ID (FR-1.1)."""
    if not isinstance(val, str):
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message=f"Video reference must be a string, got {type(val).__name__}",
            details={"field": "video", "value": val},
        )

    s = val.strip()
    if not s:
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message="Video reference cannot be empty",
            details={"field": "video", "value": val},
        )

    # 1. Direct 11-char ID
    if VIDEO_ID_REGEX.match(s):
        return s

    # 2. Parse URL
    try:
        parsed = urlparse(s)
    except Exception:
        parsed = None

    if parsed and parsed.netloc:
        hostname = (parsed.hostname or "").lower()

        if hostname in YOUTUBE_HOSTS:
            # Check query string (?v=...)
            qs = parse_qs(parsed.query)
            if "v" in qs and qs["v"]:
                candidate = qs["v"][0]
                if VIDEO_ID_REGEX.match(candidate):
                    return candidate

            # Check path segments (/embed/ID, /v/ID, /shorts/ID)
            parts = [p for p in parsed.path.split("/") if p]
            if len(parts) >= 2 and parts[0] in ("embed", "v", "shorts"):
                if VIDEO_ID_REGEX.match(parts[1]):
                    return parts[1]

        elif hostname in YOUTUBE_SHORT_HOSTS:
            # Format: youtu.be/<video_id>
            parts = [p for p in parsed.path.split("/") if p]
            if parts and VIDEO_ID_REGEX.match(parts[0]):
                return parts[0]

    raise DomainError(
        code=ErrorCode.VALIDATION_ERROR,
        message=f"Invalid video reference: '{val}'. Expected an 11-character YouTube video ID or URL.",
        details={"field": "video", "value": val},
    )


def parse_channel_ref(val: Any) -> Tuple[str, str]:
    """Validate and normalise channel URL, @handle, or ID into (kind, identifier) (FR-2.1).
    Returns ("id", channel_id) or ("handle", handle_without_at).
    """
    if not isinstance(val, str):
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message=f"Channel reference must be a string, got {type(val).__name__}",
            details={"field": "channel", "value": val},
        )

    s = val.strip()
    if not s:
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message="Channel reference cannot be empty",
            details={"field": "channel", "value": val},
        )

    # Direct Channel ID
    if CHANNEL_ID_REGEX.match(s):
        return ("id", s)

    # Direct Handle (starts with @ or standard alphanumeric username)
    if s.startswith("@") and HANDLE_REGEX.match(s):
        return ("handle", s[1:])

    # Check URL
    try:
        parsed = urlparse(s)
    except Exception:
        parsed = None

    if (
        parsed
        and parsed.netloc
        and (parsed.hostname or "").lower() in YOUTUBE_HOSTS
    ):
        parts = [p for p in parsed.path.split("/") if p]
        if parts:
            if parts[0] == "channel" and len(parts) >= 2:
                if CHANNEL_ID_REGEX.match(parts[1]):
                    return ("id", parts[1])
            elif parts[0].startswith("@"):
                handle_candidate = parts[0][1:]
                if HANDLE_REGEX.match(parts[0]):
                    return ("handle", handle_candidate)
            elif len(parts) == 1 and parts[0].startswith("@"):
                return ("handle", parts[0][1:])

    # Raw handle without leading @
    if HANDLE_REGEX.match(s):
        return ("handle", s)

    raise DomainError(
        code=ErrorCode.VALIDATION_ERROR,
        message=f"Invalid channel reference: '{val}'. Expected a YouTube channel ID (UC...), handle (@handle), or channel URL.",
        details={"field": "channel", "value": val},
    )


def validate_limit(val: Any, default: int = 10, min_val: int = 1, max_val: int = 50) -> int:
    """Validate limit parameter (ADR-004, D-4)."""
    if val is None:
        return default

    try:
        limit = int(val)
    except (ValueError, TypeError):
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message=f"Limit must be an integer between {min_val} and {max_val}, got '{val}'",
            details={"field": "limit", "value": val},
        )

    if limit < min_val or limit > max_val:
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message=f"Limit must be between {min_val} and {max_val}, got {limit}",
            details={"field": "limit", "value": limit},
        )

    return limit


def validate_constraints(
    topic: Any,
    total_minutes: Any,
    max_video_minutes: Any,
    language: Optional[str] = "en",
) -> PlaylistConstraints:
    """Validate playlist generation constraints (FR-5.1, ADR-001)."""
    if not isinstance(topic, str) or not topic.strip():
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message="Topic cannot be empty",
            details={"field": "topic", "value": topic},
        )

    try:
        tot_min = int(total_minutes)
        max_vid = int(max_video_minutes)
    except (ValueError, TypeError):
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message="Duration constraints must be positive integers",
            details={"total_minutes": total_minutes, "max_video_minutes": max_video_minutes},
        )

    if tot_min <= 0 or tot_min > 1440:
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message=f"Total minutes must be between 1 and 1440, got {tot_min}",
            details={"field": "total_minutes", "value": tot_min},
        )

    if max_vid <= 0 or max_vid > 1440:
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message=f"Maximum video minutes must be between 1 and 1440, got {max_vid}",
            details={"field": "max_video_minutes", "value": max_vid},
        )

    if max_vid > tot_min:
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message=f"max_video_minutes ({max_vid}) cannot exceed total_minutes ({tot_min})",
            details={"field": "max_video_minutes", "value": max_vid},
        )

    clean_lang = str(language).strip().lower() if language else "en"
    return PlaylistConstraints(
        topic=topic.strip(),
        total_minutes=tot_min,
        max_video_minutes=max_vid,
        language=clean_lang,
    )


def validate_proposal_id(val: Any) -> str:
    """Validate proposal ID format (ADR-009)."""
    if not isinstance(val, str) or not val.strip().startswith("prop_") or len(val.strip()) < 10:
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message=f"Invalid proposal_id: '{val}'. Expected 'prop_<id>'.",
            details={"field": "proposal_id", "value": val},
        )
    return val.strip()


def validate_scope(val: Any) -> str:
    """Validate scope for engagement analysis (FR-4.1)."""
    valid = {"all", "likes", "subscriptions", "playlists"}
    if not isinstance(val, str) or val.lower() not in valid:
        raise DomainError(
            code=ErrorCode.VALIDATION_ERROR,
            message=f"Invalid scope '{val}'. Expected one of: {sorted(list(valid))}",
            details={"field": "scope", "value": val},
        )
    return val.lower()
