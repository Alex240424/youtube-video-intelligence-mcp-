"""Scope manager enforcing least privilege conforming to SPEC-L3-01."""

from __future__ import annotations

from typing import Sequence

READ_SCOPE = "https://www.googleapis.com/auth/youtube.readonly"
WRITE_SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"

TOOL_REQUIRED_SCOPES: dict[str, list[str]] = {
    "get_video_details": [],
    "find_similar_videos": [],
    "find_similar_channels": [],
    "recommend_videos": [READ_SCOPE],
    "analyze_engagement": [READ_SCOPE],
    "plan_playlist": [],
    "create_playlist": [WRITE_SCOPE],
    "analyze_playlist": [],
    "get_quota_status": [],
}


def get_required_scopes_for_tool(tool_name: str) -> list[str]:
    """Return the exact minimal scopes required by a tool (SPEC-L3-01)."""
    if tool_name not in TOOL_REQUIRED_SCOPES:
        raise ValueError(f"Unknown tool: {tool_name}")
    return TOOL_REQUIRED_SCOPES[tool_name].copy()


def has_sufficient_scopes(granted_scopes: Sequence[str], required_scopes: Sequence[str]) -> bool:
    """Check if granted scopes satisfy required scopes."""
    granted_set = set(granted_scopes)
    for req in required_scopes:
        if req not in granted_set:
            return False
    return True
