"""FakeProvider implementation for scripted unit testing and error injection (Task T-19, IF-13, TQ-4)."""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional, Set

from youtube_mcp.models import (
    Channel,
    DomainError,
    ErrorCode,
    UserItem,
    Video,
)
from youtube_mcp.provider_interface import VideoDataProvider


class FakeProvider(VideoDataProvider):
    """Scriptable in-memory fake provider for testing and error injection."""

    def __init__(self):
        self.videos: Dict[str, Video] = {}
        self.channels: Dict[str, Channel] = {}
        self.user_likes: List[UserItem] = []
        self.user_subscriptions: List[Channel] = []
        self.user_playlists: List[Dict[str, Any]] = []
        self.created_playlists: Dict[str, Dict[str, Any]] = {}
        self.call_count: int = 0
        self.method_calls: List[str] = []
        self._injected_errors: Set[str] = set()

    def add_video(self, video: Video) -> None:
        self.videos[video.video_id] = video

    def add_channel(self, channel: Channel) -> None:
        self.channels[channel.channel_id] = channel
        if channel.handle:
            clean_h = channel.handle.lower().lstrip("@")
            self.channels[clean_h] = channel

    def inject_error(self, error_name: str) -> None:
        """Inject an error like 'quotaExceeded', 'youtubeSignupRequired', 'rateLimitExceeded'."""
        self._injected_errors.add(error_name)

    def clear_injected_errors(self) -> None:
        self._injected_errors.clear()

    def _check_injected_errors(self) -> None:
        if "quotaExceeded" in self._injected_errors:
            raise DomainError(
                code=ErrorCode.QUOTA_EXCEEDED,
                message="YouTube API quota exceeded for today.",
                retryable=False,
            )
        if "rateLimitExceeded" in self._injected_errors:
            raise DomainError(
                code=ErrorCode.RATE_LIMITED,
                message="Rate limit exceeded. Too many requests.",
                retryable=True,
            )

    def get_videos(self, video_ids: List[str]) -> List[Video]:
        self.call_count += 1
        self.method_calls.append("get_videos")
        self._check_injected_errors()

        res: List[Video] = []
        for vid in video_ids:
            if vid in self.videos:
                res.append(self.videos[vid])
        return res

    def get_channel(self, channel_ref: str) -> Channel:
        self.call_count += 1
        self.method_calls.append("get_channel")
        self._check_injected_errors()

        clean_ref = channel_ref.lstrip("@").lower()
        for ch in self.channels.values():
            if ch.channel_id == channel_ref:
                return ch
            if ch.handle and ch.handle.lower().lstrip("@") == clean_ref:
                return ch

        raise DomainError(
            code=ErrorCode.NOT_FOUND_OR_PRIVATE,
            message=f"Channel not found or private: '{channel_ref}'",
            details={"channel": channel_ref},
        )

    def search(
        self,
        query: str,
        limit: int = 10,
        channel_id: Optional[str] = None,
    ) -> List[Video]:
        self.call_count += 1
        self.method_calls.append("search")
        self._check_injected_errors()

        q_lower = query.lower()
        res: List[Video] = []
        for vid in self.videos.values():
            if channel_id and vid.channel_id != channel_id:
                continue
            text = f"{vid.title} {vid.description} {' '.join(vid.tags)}".lower()
            if any(term in text for term in q_lower.split()):
                res.append(vid)

        return res[:limit]

    def list_channel_playlists(self, channel_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        self.call_count += 1
        self.method_calls.append("list_channel_playlists")
        self._check_injected_errors()
        return []

    def list_playlist_items(self, playlist_id: str, limit: int = 50) -> List[Video]:
        self.call_count += 1
        self.method_calls.append("list_playlist_items")
        self._check_injected_errors()
        if playlist_id in self.created_playlists:
            v_ids = self.created_playlists[playlist_id]["items"]
            return [self.videos[v] for v in v_ids if v in self.videos]
        return []

    def list_user_likes(self, limit: int = 20) -> List[UserItem]:
        self.call_count += 1
        self.method_calls.append("list_user_likes")
        self._check_injected_errors()
        return self.user_likes[:limit]

    def list_user_subscriptions(self, limit: int = 20) -> List[Channel]:
        self.call_count += 1
        self.method_calls.append("list_user_subscriptions")
        self._check_injected_errors()
        return self.user_subscriptions[:limit]

    def list_user_playlists(self, limit: int = 20) -> List[Dict[str, Any]]:
        self.call_count += 1
        self.method_calls.append("list_user_playlists")
        self._check_injected_errors()
        return self.user_playlists[:limit]

    def create_playlist(
        self,
        title: str,
        description: str = "",
        privacy: str = "private",
    ) -> str:
        self.call_count += 1
        self.method_calls.append("create_playlist")
        self._check_injected_errors()

        if "youtubeSignupRequired" in self._injected_errors:
            raise DomainError(
                code=ErrorCode.YOUTUBE_SIGNUP_REQUIRED,
                message="Your Google account does not have an active YouTube channel. Please visit https://www.youtube.com to create a channel, then retry.",
                retryable=False,
            )

        pl_id = f"PL_{uuid.uuid4().hex[:12]}"
        self.created_playlists[pl_id] = {
            "title": title,
            "description": description,
            "privacy": privacy,
            "items": [],
        }
        return pl_id

    def add_playlist_item(self, playlist_id: str, video_id: str) -> str:
        self.call_count += 1
        self.method_calls.append("add_playlist_item")
        self._check_injected_errors()

        if playlist_id not in self.created_playlists:
            raise DomainError(
                code=ErrorCode.NOT_FOUND_OR_PRIVATE,
                message=f"Playlist not found: {playlist_id}",
            )

        self.created_playlists[playlist_id]["items"].append(video_id)
        return f"item_{uuid.uuid4().hex[:8]}"
