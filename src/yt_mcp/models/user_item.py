"""UserItem domain model conforming to SPEC-L1-03."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from yt_mcp.models.video import Video
from yt_mcp.models.channel import Channel


class UserItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: str  # "liked", "subscription", "playlist_item"
    video: Optional[Video] = None
    channel: Optional[Channel] = None
    added_at: Optional[datetime] = None
    source_playlist_id: Optional[str] = None
