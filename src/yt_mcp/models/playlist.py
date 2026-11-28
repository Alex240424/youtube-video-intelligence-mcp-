"""Playlist domain models conforming to SPEC-L1-02 and SPEC-L2-01."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from yt_mcp.models.untrusted import UntrustedText


class PlaylistEntry(BaseModel):
    model_config = ConfigDict(frozen=True)

    video_id: str
    title: UntrustedText
    channel_id: str
    channel_title: UntrustedText
    duration_seconds: Optional[int] = None
    position: int = 0
    added_at: Optional[datetime] = None


class PlaylistSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    title: UntrustedText
    item_count: int = 0
    privacy: str = "private"


class PlaylistRef(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    url: str
