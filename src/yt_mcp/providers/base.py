"""Provider protocol and call record conforming to SPEC-L2-01."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Generic, Optional, Protocol, Sequence, TypeVar
from yt_mcp.models.video import Video
from yt_mcp.models.channel import Channel
from yt_mcp.models.user_item import UserItem
from yt_mcp.models.playlist import PlaylistEntry, PlaylistSummary, PlaylistRef

T = TypeVar("T")


@dataclass(frozen=True)
class CallRecord:
    method: str
    units: int
    cache_hit: bool = False
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class ProviderResult(Generic[T]):
    value: T
    calls: list[CallRecord] = field(default_factory=list)
    page_count: int = 1
    truncated: bool = False


class Provider(Protocol):
    """The only boundary to YouTube Data API v3 (SPEC-L2-01, CON-6)."""

    def get_videos(self, ids: Sequence[str]) -> ProviderResult[list[Video]]:
        ...

    def get_channels(
        self,
        *,
        ids: Sequence[str] | None = None,
        handle: str | None = None,
        username: str | None = None,
    ) -> ProviderResult[list[Channel]]:
        ...

    def search_videos(
        self,
        query: str,
        *,
        max_results: int = 25,
        language: str | None = None,
    ) -> ProviderResult[list[str]]:
        ...

    def search_channels(
        self,
        query: str,
        *,
        max_results: int = 10,
    ) -> ProviderResult[list[str]]:
        ...

    def list_playlist_items(
        self,
        playlist_id: str,
        *,
        max_items: int = 50,
    ) -> ProviderResult[list[PlaylistEntry]]:
        ...

    def list_own_playlists(self) -> ProviderResult[list[PlaylistSummary]]:
        ...

    def list_liked(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        ...

    def list_subscriptions(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        ...

    def get_own_channel(self) -> ProviderResult[Channel | None]:
        ...

    def create_playlist(
        self,
        title: str,
        description: str,
        privacy: str = "private",
    ) -> ProviderResult[PlaylistRef]:
        ...

    def add_playlist_item(
        self,
        playlist_id: str,
        video_id: str,
    ) -> ProviderResult[None]:
        ...
