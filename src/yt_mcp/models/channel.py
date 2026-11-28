
"""Channel domain model conforming to SPEC-L1-02."""

from __future__ import annotations

from typing import Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field

from yt_mcp.models.untrusted import UntrustedText


class Channel(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str = Field(pattern=r"^UC[A-Za-z0-9_-]{22}$")
    title: UntrustedText
    description: UntrustedText = Field(
        default_factory=lambda: UntrustedText("")
    )
    handle: Optional[str] = Field(
        default=None,
        pattern=r"^@[A-Za-z0-9._-]{3,30}$",
    )
    topic_keywords: Tuple[str, ...] = Field(default_factory=tuple)
    country: Optional[str] = None
    subscriber_count: Optional[int] = Field(default=None, ge=0)
    video_count: int = Field(default=0, ge=0)
    uploads_playlist_id: str = Field(min_length=1)
