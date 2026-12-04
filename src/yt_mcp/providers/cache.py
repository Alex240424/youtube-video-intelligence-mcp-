"""Cache decorator wrapping any Provider conforming to SPEC-L2-05."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Optional, Sequence
from yt_mcp.models.video import Video
from yt_mcp.models.channel import Channel
from yt_mcp.models.user_item import UserItem
from yt_mcp.models.playlist import PlaylistEntry, PlaylistSummary, PlaylistRef
from yt_mcp.providers.base import CallRecord, Provider, ProviderResult


class MemoryCache:
    """In-memory cache implementation of SPEC-L2-05 wrapping any Provider."""

    def __init__(
        self,
        provider: Provider,
        public_ttl: int = 86400,
        private_ttl: int = 900,
        search_ttl: int = 21600,
    ):
        self.provider = provider
        self.public_ttl = public_ttl
        self.private_ttl = private_ttl
        self.search_ttl = search_ttl
        self.store: dict[str, tuple[float, Any]] = {}
        self.hits_today: int = 0

    def _hash_key(self, prefix: str, data: Any, user_ns: str | None = None) -> str:
        canonical = json.dumps(data, sort_keys=True)
        h = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
        if user_ns:
            return f"{user_ns}:{prefix}:{h}"
        return f"{prefix}:{h}"

    def purge_expired(self) -> None:
        now = datetime.now(timezone.utc).timestamp()
        for key in list(self.store):
            if self.store[key][0] <= now:
                del self.store[key]

    def get(self, key: str) -> Optional[Any]:
        now = datetime.now(timezone.utc).timestamp()
        if key in self.store:
            exp, val = self.store[key]
            if now < exp:
                self.hits_today += 1
                return val
            del self.store[key]
        return None

    def set(self, key: str, value: Any, ttl: int, *, public_video_verified: bool = False) -> None:
        self.purge_expired()
        from yt_mcp.providers.live import YouTubeProvider
        if isinstance(self.provider, YouTubeProvider) and not self.provider.api_key and not public_video_verified:
            return  # Other OAuth-only responses have not been verified as public.
        now = datetime.now(timezone.utc).timestamp()
        if ttl > 0:
            self.store[key] = (now + ttl, value)

    def purge_private(self, user_ns: str) -> None:
        prefix = f"{user_ns}:"
        to_del = [k for k in self.store if k.startswith(prefix)]
        for k in to_del:
            del self.store[k]

    def get_videos(self, ids: Sequence[str]) -> ProviderResult[list[Video]]:
        key = self._hash_key("videos", sorted(ids))
        cached = self.get(key)
        if cached is not None:
            return ProviderResult(
                value=cached,
                calls=[
                    CallRecord(
                        method="videos.list",
                        units=0,
                        cache_hit=True,
                    )
                ],
            )

        res = self.provider.get_videos(ids)

        # Cache only complete, non-empty responses containing explicitly
        # public metadata for every requested video.
        requested_ids = set(ids)
        returned_ids = {video.id for video in res.value}

        complete_response = (
            bool(requested_ids)
            and bool(res.value)
            and requested_ids == returned_ids
        )

        all_public = all(
            video.privacy == "public"
            for video in res.value
        )

        if complete_response and all_public:
            self.set(key, res.value, self.public_ttl, public_video_verified=True)

        return res

    def get_channels(
        self,
        *,
        ids: Sequence[str] | None = None,
        handle: str | None = None,
        username: str | None = None,
    ) -> ProviderResult[list[Channel]]:
        key = self._hash_key("channels", {"ids": sorted(ids) if ids else None, "handle": handle, "user": username})
        cached = self.get(key)
        if cached is not None:
            return ProviderResult(value=cached, calls=[CallRecord(method="channels.list", units=0, cache_hit=True)])

        res = self.provider.get_channels(ids=ids, handle=handle, username=username)
        self.set(key, res.value, self.public_ttl)
        return res

    def search_videos(
        self,
        query: str,
        *,
        max_results: int = 25,
        language: str | None = None,
    ) -> ProviderResult[list[str]]:
        key = self._hash_key("search_v", {"q": query, "m": max_results, "lang": language})
        cached = self.get(key)
        if cached is not None:
            return ProviderResult(value=cached, calls=[CallRecord(method="search.list", units=0, cache_hit=True)])

        res = self.provider.search_videos(query, max_results=max_results, language=language)
        self.set(key, res.value, self.search_ttl)
        return res

    def search_channels(
        self,
        query: str,
        *,
        max_results: int = 10,
    ) -> ProviderResult[list[str]]:
        key = self._hash_key("search_c", {"q": query, "m": max_results})
        cached = self.get(key)
        if cached is not None:
            return ProviderResult(value=cached, calls=[CallRecord(method="search.list", units=0, cache_hit=True)])

        res = self.provider.search_channels(query, max_results=max_results)
        self.set(key, res.value, self.search_ttl)
        return res

    def list_playlist_items(
        self,
        playlist_id: str,
        *,
        max_items: int = 50,
    ) -> ProviderResult[list[PlaylistEntry]]:
        key = self._hash_key("pl_items", {"pl": playlist_id, "m": max_items})
        cached = self.get(key)
        if cached is not None:
            return ProviderResult(value=cached[0], calls=[CallRecord(method="playlistItems.list", units=0, cache_hit=True)], page_count=cached[1], truncated=cached[2])

        res = self.provider.list_playlist_items(playlist_id, max_items=max_items)
        # Do not retain potentially private playlist entries across live requests.
        from yt_mcp.providers.live import YouTubeProvider
        if not isinstance(self.provider, YouTubeProvider):
            self.set(key, (res.value, res.page_count, res.truncated), self.private_ttl)
        return res

    def list_own_playlists(self) -> ProviderResult[list[PlaylistSummary]]:
        return self.provider.list_own_playlists()

    def list_liked(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        return self.provider.list_liked(max_items=max_items)

    def list_subscriptions(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        return self.provider.list_subscriptions(max_items=max_items)

    def get_own_channel(self) -> ProviderResult[Channel | None]:
        return self.provider.get_own_channel()

    def create_playlist(
        self,
        title: str,
        description: str,
        privacy: str = "private",
    ) -> ProviderResult[PlaylistRef]:
        return self.provider.create_playlist(title, description, privacy)

    def add_playlist_item(
        self,
        playlist_id: str,
        video_id: str,
    ) -> ProviderResult[None]:
        result = self.provider.add_playlist_item(playlist_id, video_id)
        self.store.clear()
        return result
