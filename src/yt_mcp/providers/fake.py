"""Fake provider for deterministic testing conforming to SPEC-L2-04."""

from __future__ import annotations

from typing import Any, Sequence
from yt_mcp.models.video import Video
from yt_mcp.models.channel import Channel
from yt_mcp.models.user_item import UserItem
from yt_mcp.models.playlist import PlaylistEntry, PlaylistSummary, PlaylistRef
from yt_mcp.providers.base import CallRecord, ProviderResult


class UnscriptedCall(Exception):
    """Raised when an unscripted method is invoked on FakeProvider."""
    pass


class FakeProvider:
    """Mock Provider that executes scripted returns or exceptions, and counts calls (SPEC-L2-04)."""

    def __init__(self, strict: bool = False):
        self.strict = strict
        self.scripts: dict[str, list[Any]] = {}
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def script(self, method: str, response_or_exception: Any, times: int = 1) -> None:
        """Queue a scripted response or Exception for a method."""
        if method not in self.scripts:
            self.scripts[method] = []
        for _ in range(times):
            self.scripts[method].append(response_or_exception)

    def call_count(self, method: str | None = None) -> int:
        """Count calls across all methods or for a specific method."""
        if method is None:
            return len(self.calls)
        return sum(1 for m, _ in self.calls if m == method)

    def _next_script(self, method: str, params: dict[str, Any], default_val: Any, units: int) -> ProviderResult[Any]:
        self.calls.append((method, params))
        queue = self.scripts.get(method)
        if queue:
            item = queue.pop(0)
            if isinstance(item, Exception):
                raise item
            if isinstance(item, ProviderResult):
                return item
            return ProviderResult(value=item, calls=[CallRecord(method=method, units=units)])
        
        if self.strict:
            raise UnscriptedCall(f"Unscripted call to FakeProvider.{method} with params {params}")
        
        return ProviderResult(value=default_val, calls=[CallRecord(method=method, units=units)])

    def get_videos(self, ids: Sequence[str]) -> ProviderResult[list[Video]]:
        return self._next_script("get_videos", {"ids": list(ids)}, [], units=1)

    def get_channels(
        self,
        *,
        ids: Sequence[str] | None = None,
        handle: str | None = None,
        username: str | None = None,
    ) -> ProviderResult[list[Channel]]:
        return self._next_script("get_channels", {"ids": ids, "handle": handle, "username": username}, [], units=1)

    def search_videos(
        self,
        query: str,
        *,
        max_results: int = 25,
        language: str | None = None,
    ) -> ProviderResult[list[str]]:
        return self._next_script("search_videos", {"query": query, "max_results": max_results, "language": language}, [], units=100)

    def search_channels(
        self,
        query: str,
        *,
        max_results: int = 10,
    ) -> ProviderResult[list[str]]:
        return self._next_script("search_channels", {"query": query, "max_results": max_results}, [], units=100)

    def list_playlist_items(
        self,
        playlist_id: str,
        *,
        max_items: int = 50,
    ) -> ProviderResult[list[PlaylistEntry]]:
        return self._next_script("list_playlist_items", {"playlist_id": playlist_id, "max_items": max_items}, [], units=1)

    def list_own_playlists(self) -> ProviderResult[list[PlaylistSummary]]:
        return self._next_script("list_own_playlists", {}, [], units=1)

    def list_liked(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        return self._next_script("list_liked", {"max_items": max_items}, [], units=1)

    def list_subscriptions(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        return self._next_script("list_subscriptions", {"max_items": max_items}, [], units=1)

    def get_own_channel(self) -> ProviderResult[Channel | None]:
        return self._next_script("get_own_channel", {}, None, units=1)

    def create_playlist(
        self,
        title: str,
        description: str,
        privacy: str = "private",
    ) -> ProviderResult[PlaylistRef]:
        ref = PlaylistRef(id="PL_fake_created_01", url="https://www.youtube.com/playlist?list=PL_fake_created_01")
        return self._next_script("create_playlist", {"title": title, "description": description, "privacy": privacy}, ref, units=50)

    def add_playlist_item(
        self,
        playlist_id: str,
        video_id: str,
    ) -> ProviderResult[None]:
        return self._next_script("add_playlist_item", {"playlist_id": playlist_id, "video_id": video_id}, None, units=50)
