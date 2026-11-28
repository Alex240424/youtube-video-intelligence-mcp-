
"""Video domain model conforming to SPEC-L1-01."""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, field_validator

from yt_mcp.models.untrusted import UntrustedText


class Video(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str = Field(pattern=r"^[A-Za-z0-9_-]{11}$")
    title: UntrustedText
    description: UntrustedText = Field(
        default_factory=lambda: UntrustedText("")
    )
    tags: Tuple[UntrustedText, ...] = Field(default_factory=tuple)
    category_id: Optional[str] = None
    channel_id: str = Field(pattern=r"^UC[A-Za-z0-9_-]{22}$")
    channel_title: UntrustedText
    published_at: Optional[datetime] = None
    duration_seconds: Optional[int] = Field(default=None, ge=0)
    language: Optional[str] = None
    language_basis: str = "metadata_only"
    privacy: str = "unknown"

    @field_validator("duration_seconds")
    @classmethod
    def normalize_zero_duration(cls, value: Optional[int]) -> Optional[int]:
        """Treat missing or zero duration as unknown (DR-6)."""
        if value == 0:
            return None
        return value
