
"""UserItem domain model conforming to SPEC-L1-03."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, model_validator

from yt_mcp.models.video import Video
from yt_mcp.models.channel import Channel


class UserItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: Literal["liked", "subscription", "playlist_item"]
    video: Optional[Video] = None
    channel: Optional[Channel] = None
    added_at: Optional[datetime] = None
    source_playlist_id: Optional[str] = None

    @model_validator(mode="after")
    def validate_item_association(self) -> "UserItem":
        """Ensure each item kind has the correct associated model."""

        if self.kind == "subscription":
            if self.channel is None or self.video is not None:
                raise ValueError(
                    "A subscription must contain a channel and no video."
                )

        elif self.kind in ("liked", "playlist_item"):
            if self.video is None or self.channel is not None:
                raise ValueError(
                    f"A {self.kind} item must contain a video and no channel."
                )

        return self
