"""Live YouTubeProvider implementation for YouTube Data API v3 (Task T-20, IF-7..9, FR-0.4)."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from youtube_mcp.auth import TokenManager
from youtube_mcp.duration import parse_duration_seconds
from youtube_mcp.models import (
    Channel,
    DomainError,
    ErrorCode,
    UserItem,
    Video,
)
from youtube_mcp.provider_interface import VideoDataProvider
from youtube_mcp.quota_guard import QuotaGuard

BASE_URL = "https://www.googleapis.com/youtube/v3"


class YouTubeProvider(VideoDataProvider):
    """Live provider communicating with YouTube Data API v3 over HTTPS."""

    def __init__(
        self,
        token_manager: Optional[TokenManager] = None,
        api_key: Optional[str] = None,
        quota_guard: Optional[QuotaGuard] = None,
    ):
        self.token_manager = token_manager
        self.api_key = api_key
        self.quota_guard = quota_guard

    def set_quota_guard(self, quota_guard: QuotaGuard) -> None:
        """Attach the registry's shared quota guard."""
        self.quota_guard = quota_guard

    def _quota_method(self, endpoint: str, method: str) -> str:
        """Map an HTTP endpoint and method to its YouTube quota cost."""
        if method == "POST":
            mapping = {
                "playlists": "playlists_insert",
                "playlistItems": "playlist_items_insert",
            }
            if endpoint not in mapping:
                raise ValueError(
                    f"No quota mapping for write endpoint: {endpoint}"
                )
            return mapping[endpoint]

        mapping = {
            "videos": "videos_list",
            "channels": "channels_list",
            "search": "search_list",
            "playlists": "playlists_list",
            "playlistItems": "playlist_items_list",
            "subscriptions": "subscriptions_list",
        }
        if endpoint not in mapping:
            raise ValueError(
                f"No quota mapping for read endpoint: {endpoint}"
            )
        return mapping[endpoint]

    def _execute_request(
        self,
        endpoint: str,
        method: str = "GET",
        params: Optional[Dict[str, Any]] = None,
        body: Optional[Dict[str, Any]] = None,
        need_write: bool = False,
    ) -> Dict[str, Any]:
        """Execute HTTPS request to YouTube Data API v3 and map errors (FR-0.4)."""
        qp = params.copy() if params else {}
        headers: Dict[str, str] = {
            "Accept": "application/json",
            "User-Agent": "YouTube-MCP-Server/1.0",
        }

        # Add OAuth bearer token or API key
        if self.token_manager:
            scope_needed = "write" if need_write else "read"
            token = self.token_manager.get_access_token(required_scope=scope_needed)
            headers["Authorization"] = f"Bearer {token}"
        elif self.api_key:
            qp["key"] = self.api_key

        url = f"{BASE_URL}/{endpoint}"
        if qp:
            url = f"{url}?{urlencode(qp)}"

        data = None
        if body:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = Request(url, data=data, headers=headers, method=method)

        # Charge before sending the request. Failed HTTP responses can still
        # consume YouTube quota, so charging after success would undercount.
        if self.quota_guard is not None:
            quota_method = self._quota_method(endpoint, method)
            self.quota_guard.charge_attempt(quota_method)

        try:
            with urlopen(req, timeout=15) as resp:
                content = resp.read().decode("utf-8")
                return json.loads(content) if content else {}
        except HTTPError as e:
            err_body = e.read().decode("utf-8") if e.fp else ""
            self._map_http_error(e.code, err_body)
            raise
        except URLError as e:
            raise DomainError(
                code=ErrorCode.INTERNAL_ERROR,
                message=f"Network error communicating with YouTube API: {e.reason}",
                retryable=True,
            )

    def _map_http_error(self, status_code: int, err_body: str) -> None:
        """Map YouTube Data API HTTP error payloads to domain errors (FR-0.4)."""
        reasons = []
        message = ""
        try:
            err_json = json.loads(err_body)
            error_obj = err_json.get("error", {})
            message = error_obj.get("message", "")
            errors_list = error_obj.get("errors", [])
            reasons = [item.get("reason", "") for item in errors_list]
        except Exception:
            pass

        if "quotaExceeded" in reasons or "dailyLimitExceeded" in reasons:
            raise DomainError(
                code=ErrorCode.QUOTA_EXCEEDED,
                message=f"YouTube Data API quota exceeded: {message}",
                retryable=False,
            )

        if "youtubeSignupRequired" in reasons:
            raise DomainError(
                code=ErrorCode.YOUTUBE_SIGNUP_REQUIRED,
                message="Your Google account does not have an active YouTube channel. Please visit https://www.youtube.com to create a channel, then retry.",
                retryable=False,
            )

        if status_code == 401 or "authError" in reasons:
            raise DomainError(
                code=ErrorCode.REAUTH_REQUIRED,
                message=f"YouTube authentication failed or expired: {message}",
                retryable=False,
            )

        if status_code == 429 or "rateLimitExceeded" in reasons or status_code in (500, 503):
            raise DomainError(
                code=ErrorCode.RATE_LIMITED,
                message=f"Rate limit or temporary server error: {message}",
                retryable=True,
            )

        if status_code == 404:
            raise DomainError(
                code=ErrorCode.NOT_FOUND_OR_PRIVATE,
                message=f"Requested YouTube resource not found: {message}",
                retryable=False,
            )

        raise DomainError(
            code=ErrorCode.INTERNAL_ERROR,
            message=f"YouTube API returned HTTP {status_code}: {message or err_body}",
            details={"status_code": status_code, "reasons": reasons},
        )

    def get_videos(self, video_ids: List[str]) -> List[Video]:
        """Fetch metadata for videos, batching up to 50 IDs per call (IF-9)."""
        if not video_ids:
            return []

        results: List[Video] = []
        batch_size = 50

        for i in range(0, len(video_ids), batch_size):
            chunk = video_ids[i : i + batch_size]
            data = self._execute_request(
                "videos",
                params={"part": "snippet,contentDetails,status", "id": ",".join(chunk)},
            )
            for item in data.get("items", []):
                snippet = item.get("snippet", {})
                content_details = item.get("contentDetails", {})
                status = item.get("status", {})
                dur_str = content_details.get("duration")

                results.append(
                    Video(
                        video_id=item["id"],
                        title=snippet.get("title", ""),
                        description=snippet.get("description", ""),
                        tags=snippet.get("tags", []),
                        category_id=snippet.get("categoryId", "0"),
                        channel_id=snippet.get("channelId", ""),
                        channel_title=snippet.get("channelTitle", ""),
                        published_at=snippet.get("publishedAt", ""),
                        duration_seconds=parse_duration_seconds(dur_str),
                        language=snippet.get("defaultLanguage") or snippet.get("defaultAudioLanguage"),
                        privacy_status=status.get("privacyStatus", "public"),
                    )
                )

        return results

    def get_channel(self, channel_ref: str) -> Channel:
        """Fetch channel metadata by ID or handle (FR-2.1)."""
        params = {"part": "snippet,statistics,topicDetails"}
        if channel_ref.startswith("UC") and len(channel_ref) == 24:
            params["id"] = channel_ref
        elif channel_ref.startswith("@"):
            params["forHandle"] = channel_ref
        else:
            params["forUsername"] = channel_ref

        data = self._execute_request("channels", params=params)
        items = data.get("items", [])
        if not items:
            raise DomainError(
                code=ErrorCode.NOT_FOUND_OR_PRIVATE,
                message=f"Channel not found or private: '{channel_ref}'",
                details={"channel": channel_ref},
            )

        item = items[0]
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        topic_details = item.get("topicDetails", {})

        subs = None
        if not stats.get("hiddenSubscriberCount", False):
            try:
                subs = int(stats.get("subscriberCount", 0))
            except Exception:
                pass

        return Channel(
            channel_id=item["id"],
            title=snippet.get("title", ""),
            description=snippet.get("description", ""),
            handle=snippet.get("customUrl"),
            topic_keywords=topic_details.get("topicCategories", []),
            country=snippet.get("country"),
            subscriber_count=subs,
            video_count=int(stats.get("videoCount", 0)),
        )

    def search(
        self,
        query: str,
        limit: int = 10,
        channel_id: Optional[str] = None,
    ) -> List[Video]:
        """Search videos and enrich with duration and metadata."""
        params: Dict[str, Any] = {
            "part": "snippet",
            "q": query,
            "type": "video",
            "maxResults": min(50, limit),
        }
        if channel_id:
            params["channelId"] = channel_id

        data = self._execute_request("search", params=params)
        items = data.get("items", [])
        video_ids = [it["id"]["videoId"] for it in items if "videoId" in it.get("id", {})]

        # Enrich with get_videos for durations
        return self.get_videos(video_ids)

    def list_channel_playlists(self, channel_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        params = {"part": "snippet", "channelId": channel_id, "maxResults": limit}
        data = self._execute_request("playlists", params=params)
        return data.get("items", [])

    def list_playlist_items(self, playlist_id: str, limit: int = 50) -> List[Video]:
        params = {"part": "snippet", "playlistId": playlist_id, "maxResults": limit}
        data = self._execute_request("playlistItems", params=params)
        v_ids = [it["snippet"]["resourceId"]["videoId"] for it in data.get("items", []) if "resourceId" in it.get("snippet", {})]
        return self.get_videos(v_ids)

    def list_user_likes(self, limit: int = 20) -> List[UserItem]:
        params = {"part": "snippet,contentDetails", "myRating": "like", "maxResults": limit}
        data = self._execute_request("videos", params=params)
        items = []
        for it in data.get("items", []):
            snippet = it.get("snippet", {})
            items.append(
                UserItem(
                    kind="liked",
                    item_id=it["id"],
                    title=snippet.get("title", ""),
                    channel_id=snippet.get("channelId", ""),
                    category_id=snippet.get("categoryId"),
                    duration_seconds=parse_duration_seconds(it.get("contentDetails", {}).get("duration")),
                    added_at=snippet.get("publishedAt", ""),
                )
            )
        return items

    def list_user_subscriptions(self, limit: int = 20) -> List[Channel]:
        params = {"part": "snippet", "mine": "true", "maxResults": limit}
        data = self._execute_request("subscriptions", params=params)
        channels = []
        for it in data.get("items", []):
            snippet = it.get("snippet", {})
            channels.append(
                Channel(
                    channel_id=snippet.get("resourceId", {}).get("channelId", ""),
                    title=snippet.get("title", ""),
                    description=snippet.get("description", ""),
                )
            )
        return channels

    def list_user_playlists(self, limit: int = 20) -> List[Dict[str, Any]]:
        params = {"part": "snippet", "mine": "true", "maxResults": limit}
        data = self._execute_request("playlists", params=params)
        return data.get("items", [])

    def create_playlist(
        self,
        title: str,
        description: str = "",
        privacy: str = "private",
    ) -> str:
        body = {
            "snippet": {"title": title, "description": description},
            "status": {"privacyStatus": privacy},
        }
        data = self._execute_request("playlists", method="POST", params={"part": "snippet,status"}, body=body, need_write=True)
        return data["id"]

    def add_playlist_item(self, playlist_id: str, video_id: str) -> str:
        body = {
            "snippet": {
                "playlistId": playlist_id,
                "resourceId": {"kind": "youtube#video", "videoId": video_id},
            }
        }
        data = self._execute_request("playlistItems", method="POST", params={"part": "snippet"}, body=body, need_write=True)
        return data["id"]
