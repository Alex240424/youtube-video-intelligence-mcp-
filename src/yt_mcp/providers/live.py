"""YouTube Data API v3 live HTTP provider conforming to SPEC-L2-02."""

from __future__ import annotations

from datetime import datetime, timezone
import os
import re
import time

def parse_timestamp(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError, AttributeError):
        return None

def windows_user_api_key():
    if os.name != "nt":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _ = winreg.QueryValueEx(key, "YT_API_KEY")
        return value if isinstance(value, str) else None
    except OSError:
        return None
from yt_mcp.config import get_config
from yt_mcp.auth.token_store import TokenStore
from yt_mcp.auth.refresh import refresh_access_token
from yt_mcp.auth.scope_manager import get_required_scopes_for_tool, has_sufficient_scopes
from typing import Any, Optional, Sequence
import httpx
from yt_mcp.models.untrusted import UntrustedText
from yt_mcp.models.video import Video
from yt_mcp.models.channel import Channel
from yt_mcp.models.user_item import UserItem
from yt_mcp.models.playlist import PlaylistEntry, PlaylistSummary, PlaylistRef
from yt_mcp.core.duration import parse_duration
from yt_mcp.providers.base import CallRecord, ProviderResult

BASE_URL = "https://www.googleapis.com/youtube/v3/"


class YouTubeProvider:
    """Official YouTube Data API v3 provider implementation (CON-1, SPEC-L2-02)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        oauth_token: Optional[str] = None,
        client: Optional[httpx.Client] = None,
    ):
        self.api_key = (api_key or os.environ.get("YT_API_KEY") or windows_user_api_key() or "").strip() or None
        self.oauth_token = oauth_token
        self.token_record = TokenStore().get_token("anon") if oauth_token is None else None
        if self.token_record:
            self.oauth_token = self.token_record.access_token
        self.scopes = list(self.token_record.scopes) if self.token_record else []
        self.quota_hook = None
        http = get_config().http
        self._client = client or httpx.Client(base_url=BASE_URL, timeout=httpx.Timeout(connect=http.connect_timeout_s, read=http.read_timeout_s, write=http.read_timeout_s, pool=http.connect_timeout_s))
        self._transient_failures = 0
        self._breaker_until = 0.0

    @property
    def auth_state(self):
        if not self.oauth_token:
            return 'unauthenticated'
        if self.token_record and self.token_record.is_expired():
            return 'expired'
        return 'authenticated' if self.scopes else 'unverified'

    def _ensure_access_token(self):
        if not self.oauth_token:
            raise RuntimeError("AUTH_REQUIRED: Authorise the account first.")
        if self.token_record:
            current = TokenStore().get_token("anon")
            if not current or current.session_id() != self.token_record.session_id():
                raise RuntimeError("AUTH_EXPIRED: Local authorization changed. Restart the server.")
            self.token_record = current
            self.oauth_token = current.access_token
            self.scopes = list(current.scopes)
        if self.token_record and self.token_record.is_expired():
            self.token_record = refresh_access_token(self.token_record)
            self.oauth_token = self.token_record.access_token
            self.scopes = list(self.token_record.scopes)

    def require_tool_auth(self, tool):
        required = get_required_scopes_for_tool(tool)
        if not required:
            return
        self._ensure_access_token()
        if not has_sufficient_scopes(self.scopes, required):
            raise RuntimeError('INSUFFICIENT_SCOPE: Required OAuth scope missing.')

    def _headers(self, requires_auth: bool = False) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if requires_auth and self.oauth_token:
            headers["Authorization"] = f"Bearer {self.oauth_token}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any],
        json_body: Any = None,
        requires_auth: bool = False,
    ) -> dict[str, Any]:
        """Execute HTTP request enforcing URL constraints and mapping errors."""
        q_params = dict(params)
        if not requires_auth and self.api_key:
            q_params["key"] = self.api_key

        use_oauth = requires_auth or (not self.api_key and bool(self.oauth_token))
        if use_oauth:
            self._ensure_access_token()
        elif not self.api_key:
            raise RuntimeError("AUTH_REQUIRED: Configure a YouTube API key or authorize the account.")
        headers = self._headers(requires_auth=use_oauth)
        config = get_config()
        cfg = config.retry
        if time.monotonic() < self._breaker_until:
            raise RuntimeError('API_UNAVAILABLE: Circuit breaker open; retry later.')
        action = 'insert' if method == 'POST' else ('search' if path == 'search' else 'list')
        attempts = cfg.max_attempts if method == 'GET' else 1
        deadline = time.monotonic() + cfg.max_total_seconds
        transient_codes = (429, 500, 502, 503, 504)

        def is_transient(response):
            if response.status_code in transient_codes:
                return True
            if response.status_code == 403:
                try:
                    reasons = {x.get('reason') for x in response.json().get('error', {}).get('errors', []) if isinstance(x, dict)}
                    return bool(reasons & {'rateLimitExceeded', 'userRateLimitExceeded'}) and not bool(reasons & {'quotaExceeded', 'dailyLimitExceeded', 'dailyLimitExceededUnreg'})
                except (ValueError, TypeError, AttributeError):
                    return False
            return False

        resp = None
        for i in range(attempts):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            if self.quota_hook:
                self.quota_hook(action)
            try:
                timeout = httpx.Timeout(connect=min(config.http.connect_timeout_s, remaining),
                    read=min(config.http.read_timeout_s, remaining), write=min(config.http.read_timeout_s, remaining),
                    pool=min(config.http.connect_timeout_s, remaining))
                resp = self._client.request(method, path, params=q_params, json=json_body, headers=headers, timeout=timeout)
            except httpx.RequestError:
                resp = None
            if resp is not None and not is_transient(resp):
                self._transient_failures = 0
                break
            if i+1 == attempts:
                break
            delay = min(cfg.base_delay_ms / 1000 * 2**i, 2)
            if resp is not None:
                try:
                    delay = max(delay, float(resp.headers.get('Retry-After', '0')))
                except ValueError:
                    pass  # Date-form Retry-After is not parsed; bounded backoff remains.
            if time.monotonic() + delay >= deadline:
                break
            time.sleep(delay)
        if resp is None or is_transient(resp):
            self._transient_failures += 1
            if self._transient_failures >= config.breaker.failures:
                self._breaker_until = time.monotonic() + config.breaker.open_seconds
                self._transient_failures = 0
        if resp is None:
            raise RuntimeError('API_UNAVAILABLE: Network request failed or retry budget elapsed.') from None

        if resp.status_code >= 400:
            error_json = {}
            try:
                error_json = resp.json().get("error", {})
            except Exception:
                pass

            error_json = error_json if isinstance(error_json, dict) else {}
            errors = error_json.get("errors", [])
            reason = errors[0].get("reason", "") if isinstance(errors, list) and errors and isinstance(errors[0], dict) else ""

            if reason in ("quotaExceeded", "dailyLimitExceeded", "dailyLimitExceededUnreg") or resp.status_code == 403 and "quota" in resp.text.lower():
                raise RuntimeError("QUOTA_EXCEEDED: Daily YouTube quota is used up.")
            if reason == "youtubeSignupRequired":
                raise RuntimeError("SIGNUP_REQUIRED: Create a YouTube channel on this Google account.")
            if reason in ("rateLimitExceeded", "userRateLimitExceeded") or resp.status_code == 429:
                raise RuntimeError("RATE_LIMITED: Google API rate limit exceeded.")
            if resp.status_code in (401,):
                raise RuntimeError("AUTH_EXPIRED: Token expired or invalid.")
            if resp.status_code == 404:
                raise RuntimeError("NOT_FOUND_OR_PRIVATE: Resource not found or private.")

            if resp.status_code == 400:
                raise RuntimeError("INVALID_INPUT: YouTube rejected the request (HTTP 400). Check request parameters and credentials.")
            if resp.status_code == 403:
                raise RuntimeError("INSUFFICIENT_SCOPE: YouTube denied the request (HTTP 403). Check permissions and API restrictions.")
            raise RuntimeError(f"API_UNAVAILABLE: YouTube API returned HTTP {resp.status_code}.")

        return resp.json()

    def get_videos(self, ids: Sequence[str]) -> ProviderResult[list[Video]]:
        if not ids:
            return ProviderResult(value=[], calls=[])

        videos: list[Video] = []
        calls: list[CallRecord] = []

        # Batch up to 50 IDs (IF-9)
        for i in range(0, len(ids), 50):
            chunk = ids[i : i + 50]
            params = {
                "part": "snippet,contentDetails,statistics,status",
                "id": ",".join(chunk),
            }
            data = self._request("GET", "videos", params)
            calls.append(CallRecord(method="videos.list", units=1))

            for item in data.get("items", []):
                snippet = item.get("snippet", {})
                content = item.get("contentDetails", {})
                status = item.get("status", {})

                dur_iso = content.get("duration")
                dur_sec = parse_duration(dur_iso)
                pub_dt = parse_timestamp(snippet.get("publishedAt"))

                tags = tuple(UntrustedText(t) for t in snippet.get("tags", []))
                lang = snippet.get("defaultAudioLanguage") or snippet.get("defaultLanguage")
                language_basis = "audio_language_metadata" if snippet.get("defaultAudioLanguage") else ("title_description_language_metadata" if lang else "unknown")
                if lang and "-" in lang:
                    lang = lang.split("-")[0]
                markers = {"hindi": "hi", "telugu": "te", "tamil": "ta", "english": "en", "spanish": "es", "french": "fr"}
                match = re.search(r"(?:\bin\s+|\()(?P<language>hindi|telugu|tamil|english|spanish|french)\b", snippet.get("title", ""), re.I)
                if match and lang and markers[match.group("language").lower()] != lang.lower():
                    lang = None  # Conflicting metadata: do not certify language.
                    language_basis = "conflicting_metadata"

                v = Video(
                    id=item["id"],
                    title=UntrustedText(snippet.get("title", "")),
                    description=UntrustedText(snippet.get("description", "")),
                    tags=tags,
                    category_id=snippet.get("categoryId"),
                    channel_id=snippet.get("channelId", ""),
                    channel_title=UntrustedText(snippet.get("channelTitle", "")),
                    published_at=pub_dt,
                    duration_seconds=dur_sec,
                    language=lang,
                    language_basis=language_basis,
                    privacy=status.get("privacyStatus", "unknown"),
                )
                videos.append(v)

        return ProviderResult(value=videos, calls=calls)

    def get_channels(
        self,
        *,
        ids: Sequence[str] | None = None,
        handle: str | None = None,
        username: str | None = None,
    ) -> ProviderResult[list[Channel]]:
        if ids and len(ids) > 50:
            results = [self.get_channels(ids=ids[i:i+50]) for i in range(0, len(ids), 50)]
            return ProviderResult(value=[v for r in results for v in r.value], calls=[c for r in results for c in r.calls], page_count=len(results))
        params: dict[str, Any] = {"part": "snippet,contentDetails,statistics,topicDetails"}
        if ids:
            params["id"] = ",".join(ids[:50])
        elif handle:
            params["forHandle"] = handle
        elif username:
            params["forUsername"] = username
        else:
            return ProviderResult(value=[], calls=[])

        data = self._request("GET", "channels", params)
        calls = [CallRecord(method="channels.list", units=1)]
        channels = []
        for item in data.get("items", []):
            snip = item.get("snippet", {})
            stats = item.get("statistics", {})
            cd = item.get("contentDetails", {})
            topics = item.get("topicDetails", {}).get("topicCategories", [])

            sub_count = int(stats["subscriberCount"]) if "subscriberCount" in stats and not stats.get("hiddenSubscriberCount") else None
            vid_count = int(stats.get("videoCount", 0))
            uploads_pl = cd.get("relatedPlaylists", {}).get("uploads", f"UU{item['id'][2:]}")

            c = Channel(
                id=item["id"],
                title=UntrustedText(snip.get("title", "")),
                description=UntrustedText(snip.get("description", "")),
                handle=snip.get("customUrl"),
                topic_keywords=tuple(topics),
                country=snip.get("country"),
                subscriber_count=sub_count,
                video_count=vid_count,
                uploads_playlist_id=uploads_pl,
            )
            channels.append(c)

        return ProviderResult(value=channels, calls=calls)

    def search_videos(
        self,
        query: str,
        *,
        max_results: int = 25,
        language: str | None = None,
    ) -> ProviderResult[list[str]]:
        params: dict[str, Any] = {
            "part": "id",
            "type": "video",
            "q": query,
            "maxResults": min(max_results, 50),
            "safeSearch": "moderate",
        }
        if language:
            params["relevanceLanguage"] = language

        data = self._request("GET", "search", params)
        calls = [CallRecord(method="search.list", units=100)]
        ids = [item["id"]["videoId"] for item in data.get("items", []) if "videoId" in item.get("id", {})]
        return ProviderResult(value=ids[:max_results], calls=calls)

    def search_channels(
        self,
        query: str,
        *,
        max_results: int = 10,
    ) -> ProviderResult[list[str]]:
        params: dict[str, Any] = {
            "part": "id",
            "type": "channel",
            "q": query,
            "maxResults": min(max_results, 50),
            "safeSearch": "moderate",
        }
        data = self._request("GET", "search", params)
        calls = [CallRecord(method="search.list", units=100)]
        ids = [item["id"]["channelId"] for item in data.get("items", []) if "channelId" in item.get("id", {})]
        return ProviderResult(value=ids[:max_results], calls=calls)

    def _paged_items(self, path, params, limit, requires_auth=True):
        if limit <= 0:
            return [], [], False
        items, calls = [], []
        next_page = None
        seen = set()
        while len(items) < limit and len(calls) < 10:
            q = dict(params, maxResults=min(50, limit - len(items)))
            if next_page:
                q["pageToken"] = next_page
            data = self._request("GET", path, q, requires_auth=requires_auth)
            calls.append(CallRecord(method=path + ".list", units=1))
            items.extend(data.get("items", []))
            next_page = data.get("nextPageToken")
            if not next_page or next_page in seen:
                break
            seen.add(next_page)
        return items[:limit], calls, bool(next_page) or len(items) > limit

    def list_playlist_items(
        self,
        playlist_id: str,
        *,
        max_items: int = 50,
    ) -> ProviderResult[list[PlaylistEntry]]:
        entries: list[PlaylistEntry] = []
        calls: list[CallRecord] = []
        next_page = None

        seen_pages = set()
        missing_id = False
        while len(entries) < max_items and len(calls) < 10:
            params: dict[str, Any] = {
                "part": "snippet,contentDetails",
                "playlistId": playlist_id,
                "maxResults": min(50, max_items - len(entries)),
            }
            if next_page:
                params["pageToken"] = next_page

            data = self._request("GET", "playlistItems", params, requires_auth=bool(self.oauth_token) and not playlist_id.startswith("UU"))
            calls.append(CallRecord(method="playlistItems.list", units=1))

            for item in data.get("items", []):
                snip = item.get("snippet", {})
                cd = item.get("contentDetails", {})
                vid = cd.get("videoId") or snip.get("resourceId", {}).get("videoId")
                if not vid:
                    missing_id = True
                    continue
                pub_dt = parse_timestamp(snip.get("publishedAt"))
                entries.append(PlaylistEntry(
                    video_id=vid,
                    title=UntrustedText(snip.get("title", "")),
                    channel_id=snip.get("channelId", ""),
                    channel_title=UntrustedText(snip.get("channelTitle", "")),
                    duration_seconds=None,
                    position=snip.get("position", 0),
                    added_at=pub_dt,
                ))

            next_page = data.get("nextPageToken")
            if not next_page or next_page in seen_pages:
                break
            seen_pages.add(next_page)

        return ProviderResult(value=entries[:max_items], calls=calls, page_count=len(calls), truncated=missing_id or bool(next_page) or len(entries) > max_items)

    def list_own_playlists(self) -> ProviderResult[list[PlaylistSummary]]:
        params = {"part": "snippet,contentDetails,status", "mine": "true"}
        raw_items, calls, truncated = self._paged_items("playlists", params, get_config().library.max_playlists)
        summaries = []
        for item in raw_items:
            snip = item.get("snippet", {})
            cd = item.get("contentDetails", {})
            summaries.append(PlaylistSummary(
                id=item["id"],
                title=UntrustedText(snip.get("title", "")),
                item_count=cd.get("itemCount", 0),
                privacy=item.get("status", {}).get("privacyStatus", "private"),
            ))
        return ProviderResult(value=summaries, calls=calls, page_count=len(calls), truncated=truncated)

    def list_liked(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        return self._list_user_playlist_items("LL", "liked", max_items)

    def _list_user_playlist_items(self, playlist_id: str, kind: str, max_items: int) -> ProviderResult[list[UserItem]]:
        calls: list[CallRecord] = []
        items: list[UserItem] = []
        params = {"part": "snippet,contentDetails", "playlistId": playlist_id}
        rows, calls, truncated = self._paged_items("playlistItems", params, max_items)
        page_count = len(calls)

        vids = []
        raw_items = []
        for it in rows:
            snip = it.get("snippet", {})
            vid = it.get("contentDetails", {}).get("videoId") or snip.get("resourceId", {}).get("videoId")
            dt = parse_timestamp(snip.get("publishedAt"))
            if not vid:
                # No original identity is available; report incomplete coverage.
                truncated = True
                continue
            raw_items.append((vid, dt))
            vids.append(vid)

        # Batch fetch video metadata
        vid_map = {}
        if vids:
            v_res = self.get_videos(vids)
            calls.extend(v_res.calls)
            vid_map = {v.id: v for v in v_res.value}

        for vid, dt in raw_items:
            v = vid_map.get(vid)
            items.append(UserItem(kind=kind, video_id=vid, video=v, channel=None, added_at=dt, source_playlist_id=playlist_id))

        return ProviderResult(value=items, calls=calls, page_count=page_count, truncated=truncated)

    def list_subscriptions(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        params = {"part": "snippet", "mine": "true"}
        rows, calls, truncated = self._paged_items("subscriptions", params, max_items)
        items = []
        for it in rows:
            snip = it.get("snippet", {})
            dt = parse_timestamp(snip.get("publishedAt"))
            ch_id = snip.get("resourceId", {}).get("channelId", "")
            if not ch_id:
                truncated = True
                continue
            ch = Channel(
                id=ch_id,
                title=UntrustedText(snip.get("title", "")),
                description=UntrustedText(snip.get("description", "")),
                uploads_playlist_id=f"UU{ch_id[2:]}" if len(ch_id) > 2 else "",
            )
            items.append(UserItem(kind="subscription", video=None, channel=ch, channel_id=ch_id, added_at=dt))
        return ProviderResult(value=items, calls=calls, page_count=len(calls), truncated=truncated)

    def get_own_channel(self) -> ProviderResult[Channel | None]:
        params = {"part": "snippet,contentDetails,statistics", "mine": "true"}
        try:
            data = self._request("GET", "channels", params, requires_auth=True)
        except RuntimeError as e:
            if "SIGNUP_REQUIRED" in str(e):
                return ProviderResult(value=None, calls=[CallRecord(method="channels.list", units=1)])
            raise

        calls = [CallRecord(method="channels.list", units=1)]
        items = data.get("items", [])
        if not items:
            return ProviderResult(value=None, calls=calls)

        item = items[0]
        snip = item.get("snippet", {})
        cd = item.get("contentDetails", {})
        stats = item.get("statistics", {})
        ch = Channel(
            id=item["id"],
            title=UntrustedText(snip.get("title", "")),
            description=UntrustedText(snip.get("description", "")),
            handle=snip.get("customUrl"),
            subscriber_count=int(stats.get("subscriberCount", 0)) if "subscriberCount" in stats else None,
            video_count=int(stats.get("videoCount", 0)),
            uploads_playlist_id=cd.get("relatedPlaylists", {}).get("uploads", f"UU{item['id'][2:]}"),
        )
        return ProviderResult(value=ch, calls=calls)

    def create_playlist(
        self,
        title: str,
        description: str,
        privacy: str = "private",
    ) -> ProviderResult[PlaylistRef]:
        body = {
            "snippet": {"title": title, "description": description},
            "status": {"privacyStatus": privacy},
        }
        data = self._request("POST", "playlists", {"part": "snippet,status"}, json_body=body, requires_auth=True)
        pid = data["id"]
        ref = PlaylistRef(id=pid, url=f"https://www.youtube.com/playlist?list={pid}")
        return ProviderResult(value=ref, calls=[CallRecord(method="playlists.insert", units=50)])

    def add_playlist_item(
        self,
        playlist_id: str,
        video_id: str,
    ) -> ProviderResult[None]:
        body = {
            "snippet": {
                "playlistId": playlist_id,
                "resourceId": {"kind": "youtube#video", "videoId": video_id},
            }
        }
        self._request("POST", "playlistItems", {"part": "snippet"}, json_body=body, requires_auth=True)
        return ProviderResult(value=None, calls=[CallRecord(method="playlistItems.insert", units=50)])
