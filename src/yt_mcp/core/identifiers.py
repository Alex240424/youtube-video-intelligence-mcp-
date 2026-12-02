"""Identifier parsing pure functions conforming to SPEC-L4-01."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

VIDEO_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{11}$")
CHANNEL_ID_REGEX = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
CHANNEL_HANDLE_REGEX = re.compile(r"^@[A-Za-z0-9._-]{3,30}$")

ALLOWED_VIDEO_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}


def parse_video_ref(text: str) -> str:
    """Parse a video reference (raw ID or URL) into an 11-char video ID (SPEC-L4-01).
    
    Raises ValueError with field='video' if invalid.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Video reference cannot be empty")
    
    text = text.strip()
    if VIDEO_ID_REGEX.fullmatch(text):
        return text

    try:
        parsed = urlparse(text)
    except Exception as e:
        raise ValueError(f"Malformed URL: {e}")

    if parsed.scheme not in ("http", "https") or parsed.username or parsed.password:
        raise ValueError("Use an official HTTP(S) YouTube URL.")
    host = (parsed.hostname or "").lower()
    if host.startswith("www.") and host not in ALLOWED_VIDEO_HOSTS:
        host = host[4:]

    if host not in ALLOWED_VIDEO_HOSTS:
        raise ValueError(f"Invalid host '{parsed.hostname}'. Must be an official YouTube domain.")

    # Format 1: youtu.be/<id>
    if host == "youtu.be":
        path_parts = parsed.path.strip("/").split("/")
        if path_parts and VIDEO_ID_REGEX.fullmatch(path_parts[0]):
            return path_parts[0]
        raise ValueError(f"Invalid youtu.be path: '{parsed.path}'")

    # Format 2: /watch?v=<id>
    if parsed.path == "/watch":
        qs = parse_qs(parsed.query)
        v_list = qs.get("v")
        if v_list and VIDEO_ID_REGEX.fullmatch(v_list[0]):
            return v_list[0]
        raise ValueError("Missing or invalid 'v' query parameter in /watch URL")

    # Format 3: /shorts/<id>, /embed/<id>, /live/<id>
    parts = parsed.path.strip("/").split("/")
    if len(parts) >= 2 and parts[0] in ("shorts", "embed", "live"):
        vid = parts[1]
        if VIDEO_ID_REGEX.fullmatch(vid):
            return vid
        raise ValueError(f"Invalid {parts[0]} video ID: '{vid}'")

    raise ValueError(f"Could not extract a valid 11-character video ID from: '{text}'")


def parse_channel_ref(text: str) -> tuple[str, str]:
    """Parse a channel reference into (type, value) where type in ('id', 'handle', 'username').
    
    Raises ValueError if invalid or if legacy /c/ URL is provided.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Channel reference cannot be empty")

    text = text.strip()

    # Raw Channel ID: UC...
    if CHANNEL_ID_REGEX.fullmatch(text):
        return ("id", text)

    # Raw Handle: @...
    if CHANNEL_HANDLE_REGEX.fullmatch(text):
        return ("handle", text)

    try:
        parsed = urlparse(text)
    except Exception as e:
        raise ValueError(f"Malformed channel reference: {e}")

    if parsed.scheme not in ("http", "https") or parsed.username or parsed.password:
        raise ValueError("Use an official HTTP(S) YouTube URL.")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_VIDEO_HOSTS or host == "youtu.be":
        raise ValueError(f"Invalid host '{parsed.hostname}'. Must be an official YouTube domain.")

    parts = parsed.path.strip("/").split("/")
    if not parts or not parts[0]:
        raise ValueError("Invalid YouTube channel URL path")

    if parts[0].startswith("@"):
        if CHANNEL_HANDLE_REGEX.fullmatch(parts[0]):
            return ("handle", parts[0])
        raise ValueError(f"Invalid channel handle: '{parts[0]}'")

    if parts[0] == "channel" and len(parts) >= 2:
        cid = parts[1]
        if CHANNEL_ID_REGEX.fullmatch(cid):
            return ("id", cid)
        raise ValueError(f"Invalid channel ID in URL: '{cid}'")

    if parts[0] == "user" and len(parts) >= 2:
        return ("username", parts[1])

    if parts[0] == "c" and len(parts) >= 2:
        raise ValueError("Legacy /c/<name> URLs require resolving via 100-unit search. Please supply the @handle or UC... channel ID.")

    raise ValueError(f"Could not parse channel reference: '{text}'")
