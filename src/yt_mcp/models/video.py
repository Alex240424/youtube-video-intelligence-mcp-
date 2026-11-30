"""Video domain model conforming to SPEC-L1-01."""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Tuple
from pydantic import BaseModel, ConfigDict, Field
from yt_mcp.models.untrusted import UntrustedText


class Video(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=11, max_length=11)
    title: UntrustedText
    description: UntrustedText = Field(default_factory=lambda: UntrustedText(""))
    tags: Tuple[UntrustedText, ...] = Field(default_factory=tuple)
    category_id: Optional[str] = None
    channel_id: str
    channel_title: UntrustedText
    published_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    language: Optional[str] = None
    language_basis: str = "metadata_only"
    privacy: str = "public"
