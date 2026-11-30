"""Channel domain model conforming to SPEC-L1-02."""

from __future__ import annotations

from typing import Optional, Tuple
from pydantic import BaseModel, ConfigDict, Field
from yt_mcp.models.untrusted import UntrustedText


class Channel(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    title: UntrustedText
    description: UntrustedText = Field(default_factory=lambda: UntrustedText(""))
    handle: Optional[str] = None
    topic_keywords: Tuple[str, ...] = Field(default_factory=tuple)
    country: Optional[str] = None
    subscriber_count: Optional[int] = None
    video_count: int = 0
    uploads_playlist_id: str
