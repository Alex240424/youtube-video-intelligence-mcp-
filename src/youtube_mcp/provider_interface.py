"""VideoDataProvider abstract interface isolating all YouTube interactions (Task T-19, SE-6, CON-6)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from youtube_mcp.models import Channel, UserItem, Video


class VideoDataProvider(ABC):
    """Abstract provider interface for all YouTube data operations (SE-6)."""

    @abstractmethod
    def get_videos(self, video_ids: List[str]) -> List[Video]:
        """Fetch normalized metadata for a list of video IDs (batch up to 50, IF-9)."""
        pass

    @abstractmethod
    def get_channel(self, channel_ref: str) -> Channel:
        """Fetch channel metadata by channel ID or handle (FR-2.1)."""
        pass

    @abstractmethod
    def search(
        self,
        query: str,
        limit: int = 10,
        channel_id: Optional[str] = None,
    ) -> List[Video]:
        """Search videos by query and optional channel filter."""
        pass

    @abstractmethod
    def list_channel_playlists(self, channel_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """List public playlists belonging to a channel."""
        pass

    @abstractmethod
    def list_playlist_items(self, playlist_id: str, limit: int = 50) -> List[Video]:
        """List videos contained in a playlist."""
        pass

    @abstractmethod
    def list_user_likes(self, limit: int = 20) -> List[UserItem]:
        """Fetch items from user's liked videos."""
        pass

    @abstractmethod
    def list_user_subscriptions(self, limit: int = 20) -> List[Channel]:
        """Fetch channels the user is subscribed to."""
        pass

    @abstractmethod
    def list_user_playlists(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Fetch playlists created by the user."""
        pass

    @abstractmethod
    def create_playlist(
        self,
        title: str,
        description: str = "",
        privacy: str = "private",
    ) -> str:
        """Create a new playlist in user account. Returns created playlist ID (FR-5.12)."""
        pass

    @abstractmethod
    def add_playlist_item(self, playlist_id: str, video_id: str) -> str:
        """Add a video to a playlist. Returns created playlistItem ID."""
        pass
