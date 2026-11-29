
"""UserItem domain model conforming to SPEC-L1-03."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from yt_mcp.models.video import Video
from yt_mcp.models.channel import Channel


class UserItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: Literal["liked", "subscription", "playlist_item"]
    video: Optional[Video] = None
    channel: Optional[Channel] = None
    added_at: Optional[datetime] = None
    source_playlist_id: Optional[str] = None
    video_id: Optional[str] = Field(default=None, pattern=r"^[A-Za-z0-9_-]{11}$")
    channel_id: Optional[str] = Field(default=None, pattern=r"^UC[A-Za-z0-9_-]{22}$")

    @model_validator(mode="after")
    def validate_item_association(self) -> "UserItem":
        """Preserve identity even when metadata is unavailable."""
        if self.kind == "subscription":
            if self.video is not None or self.video_id is not None:
                raise ValueError("A subscription cannot contain a video or video ID.")
            if self.channel is not None:
                if self.channel_id is not None and self.channel_id != self.channel.id:
                    raise ValueError("Subscription channel ID does not match metadata.")
                object.__setattr__(self, "channel_id", self.channel.id)
            if self.channel_id is None:
                raise ValueError("A subscription requires a channel ID or channel metadata.")
        else:
            if self.channel is not None or self.channel_id is not None:
                raise ValueError("A video library item cannot contain a channel or channel ID.")
            if self.video is not None:
                if self.video_id is not None and self.video_id != self.video.id:
                    raise ValueError("Library video ID does not match metadata.")
                object.__setattr__(self, "video_id", self.video.id)
            if self.video_id is None:
                raise ValueError("A video library item requires a video ID or video metadata.")
        return self
