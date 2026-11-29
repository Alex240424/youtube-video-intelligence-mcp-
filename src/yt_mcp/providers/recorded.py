"""Recorded provider replaying sanitized fixture files conforming to SPEC-L2-03."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Sequence
from yt_mcp.models.untrusted import UntrustedText
from yt_mcp.models.video import Video
from yt_mcp.models.channel import Channel
from yt_mcp.models.user_item import UserItem
from yt_mcp.models.playlist import PlaylistEntry, PlaylistSummary, PlaylistRef
from yt_mcp.providers.base import CallRecord, ProviderResult


class RecordedProvider:
    """Offline recorded fixture provider for deterministic testing (SPEC-L2-03, TQ-5)."""

    def __init__(self, fixtures_dir: Path | str | None = None):
        if fixtures_dir is None:
            # Look relative to file or cwd
            cand = Path("tests/fixtures")
            if not cand.exists():
                cand = Path(__file__).resolve().parent.parent.parent.parent / "tests" / "fixtures"
            fixtures_dir = cand
        self.fixtures_dir = Path(fixtures_dir)

        self._videos: dict[str, Video] = {}
        self._channels: dict[str, Channel] = {}
        self._user_library: dict[str, Any] = {}
        self._created_playlists: dict[str, dict[str, Any]] = {}
        self._load_fixtures()

    def _load_fixtures(self) -> None:
        # Load synthetic_videos.json
        v_path = self.fixtures_dir / "synthetic_videos.json"
        if v_path.is_file():
            with open(v_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                video_list = data if isinstance(data, list) else data.get("videos", [])
                for item in video_list:
                    vid_id = item.get("video_id") or item.get("id")
                    if not vid_id:
                        continue
                    pub_str = item.get("published_at")
                    dt = datetime.fromisoformat(pub_str.replace("Z", "+00:00")) if pub_str else None
                    tags = tuple(UntrustedText(t) for t in item.get("tags", []))
                    vid = Video(
                        id=vid_id,
                        title=UntrustedText(item["title"]),
                        description=UntrustedText(item.get("description", "")),
                        tags=tags,
                        category_id=item.get("category_id"),
                        channel_id=item.get("channel_id", "UC_default_chan"),
                        channel_title=UntrustedText(item.get("channel_title", "Default Channel")),
                        published_at=dt,
                        duration_seconds=item.get("duration_seconds"),
                        language=item.get("language"),
                        privacy=item.get("privacy_status") or item.get("privacy", "public"),
                    )
                    self._videos[vid.id] = vid

        # Load synthetic_channels.json
        c_path = self.fixtures_dir / "synthetic_channels.json"
        if c_path.is_file():
            with open(c_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                chan_list = data if isinstance(data, list) else data.get("channels", [])
                for item in chan_list:
                    cid = item.get("channel_id") or item.get("id")
                    if not cid:
                        continue
                    ch = Channel(
                        id=cid,
                        title=UntrustedText(item["title"]),
                        description=UntrustedText(item.get("description", "")),
                        handle=item.get("handle"),
                        topic_keywords=tuple(item.get("topic_keywords", [])),
                        country=item.get("country"),
                        subscriber_count=item.get("subscriber_count"),
                        video_count=item.get("video_count", 0),
                        uploads_playlist_id=item.get("uploads_playlist_id", f"UU{cid[2:]}"),
                    )
                    self._channels[ch.id] = ch

        # Load synthetic_user_library.json
        u_path = self.fixtures_dir / "synthetic_user_library.json"
        if u_path.is_file():
            with open(u_path, "r", encoding="utf-8") as f:
                self._user_library = json.load(f)

    def get_videos(self, ids: Sequence[str]) -> ProviderResult[list[Video]]:
        found = [self._videos[vid] for vid in ids if vid in self._videos]
        return ProviderResult(value=found, calls=[CallRecord(method="videos.list", units=1)])

    def get_channels(
        self,
        *,
        ids: Sequence[str] | None = None,
        handle: str | None = None,
        username: str | None = None,
    ) -> ProviderResult[list[Channel]]:
        found = []
        if ids:
            found.extend([self._channels[cid] for cid in ids if cid in self._channels])
        elif handle:
            norm_handle = handle.lower().lstrip("@")
            found.extend([c for c in self._channels.values() if c.handle and c.handle.lower().lstrip("@") == norm_handle])
        elif username:
            found.extend([c for c in self._channels.values() if c.title.lower() == username.lower()])
        return ProviderResult(value=found, calls=[CallRecord(method="channels.list", units=1)])

    def search_videos(
        self,
        query: str,
        *,
        max_results: int = 25,
        language: str | None = None,
    ) -> ProviderResult[list[str]]:
        terms = [t.lower() for t in query.split() if len(t) > 2]
        matches = []
        for vid, v in self._videos.items():
            text_corpus = f"{v.title} {v.description} {' '.join(v.tags)}".lower()
            if any(term in text_corpus for term in terms):
                matches.append(vid)
        if not matches:
            matches = list(self._videos.keys())
        return ProviderResult(value=matches[:max_results], calls=[CallRecord(method="search.list", units=100)])

    def search_channels(
        self,
        query: str,
        *,
        max_results: int = 10,
    ) -> ProviderResult[list[str]]:
        terms = [t.lower() for t in query.split() if len(t) > 2]
        matches = []
        for cid, c in self._channels.items():
            corpus = f"{c.title} {c.description} {' '.join(c.topic_keywords)}".lower()
            if any(term in corpus for term in terms):
                matches.append(cid)
        if not matches:
            matches = list(self._channels.keys())
        return ProviderResult(value=matches[:max_results], calls=[CallRecord(method="search.list", units=100)])

    def list_playlist_items(
        self,
        playlist_id: str,
        *,
        max_items: int = 50,
    ) -> ProviderResult[list[PlaylistEntry]]:
        if playlist_id in self._created_playlists:
            entries = []
            for i, vid in enumerate(self._created_playlists[playlist_id]["items"][:max_items]):
                v = self._videos.get(vid)
                title = v.title if v else UntrustedText("Unknown")
                ch_id = v.channel_id if v else "UC_unknown"
                ch_title = v.channel_title if v else UntrustedText("Unknown")
                dur = v.duration_seconds if v else None
                entries.append(PlaylistEntry(
                    video_id=vid,
                    title=title,
                    channel_id=ch_id,
                    channel_title=ch_title,
                    duration_seconds=dur,
                    position=i,
                    added_at=datetime.now(timezone.utc),
                ))
            return ProviderResult(value=entries, calls=[CallRecord(method="playlistItems.list", units=1)])

        # Match actual fixture membership, not the entire video catalog.
        raw = next((p for p in self._user_library.get('playlists', []) if p.get('id', p.get('playlist_id')) == playlist_id), None)
        if raw is not None:
            selected = [(vid, self._videos.get(vid)) for vid in raw.get('items', [])]
        else:
            selected = [(vid,v) for vid,v in self._videos.items() if 'UU'+v.channel_id[2:] == playlist_id]
        entries = []
        for i, (vid, v) in enumerate(selected[:max_items]):
            entries.append(PlaylistEntry(
                video_id=vid,
                title=v.title if v else UntrustedText("Unavailable video"),
                channel_id=v.channel_id if v else "",
                channel_title=v.channel_title if v else UntrustedText(""),
                duration_seconds=v.duration_seconds if v else None,
                position=i,
                added_at=v.published_at if v else None,
            ))
        return ProviderResult(value=entries, calls=[CallRecord(method="playlistItems.list", units=1)])

    def list_own_playlists(self) -> ProviderResult[list[PlaylistSummary]]:
        summaries = [
            PlaylistSummary(id=pid, title=UntrustedText(p["title"]), item_count=len(p["items"]), privacy=p["privacy"])
            for pid, p in self._created_playlists.items()
        ]
        raw_pl = self._user_library.get("playlists", [])
        for p in raw_pl:
            summaries.append(PlaylistSummary(
                id=p.get("id", p.get("playlist_id")),
                title=UntrustedText(p["title"]),
                item_count=p.get("item_count", len(p.get("items", []))),
                privacy=p.get("privacy", "public"),
            ))
        return ProviderResult(value=summaries, calls=[CallRecord(method="playlists.list", units=1)])

    def list_liked(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        raw_likes = self._user_library.get("likes", [])
        items = []
        for l in raw_likes[:max_items]:
            video_id = l.get("video_id") or l.get("item_id")
            v = self._videos.get(video_id)
            dt = datetime.fromisoformat(l["added_at"].replace("Z", "+00:00"))
            items.append(UserItem(
                kind="liked",
                video_id=video_id,
                video=v,
                channel=None,
                added_at=dt,
                source_playlist_id="LL",
            ))
        return ProviderResult(value=items, calls=[CallRecord(method="playlistItems.list", units=1)])

    def list_subscriptions(self, *, max_items: int = 50) -> ProviderResult[list[UserItem]]:
        raw_subs = self._user_library.get("subscriptions", [])
        items = []
        for s in raw_subs[:max_items]:
            ch = self._channels.get(s["channel_id"])
            dt = datetime.fromisoformat(s["added_at"].replace("Z", "+00:00")) if s.get("added_at") else None
            items.append(UserItem(
                kind="subscription",
                channel_id=s["channel_id"],
                video=None,
                channel=ch,
                added_at=dt,
            ))
        return ProviderResult(value=items, calls=[CallRecord(method="subscriptions.list", units=1)])

    def get_own_channel(self) -> ProviderResult[Channel | None]:
        if self._channels:
            return ProviderResult(value=list(self._channels.values())[0], calls=[CallRecord(method="channels.list", units=1)])
        return ProviderResult(value=None, calls=[CallRecord(method="channels.list", units=1)])

    def create_playlist(
        self,
        title: str,
        description: str,
        privacy: str = "private",
    ) -> ProviderResult[PlaylistRef]:
        pid = f"PL_rec_{len(self._created_playlists) + 1:04d}"
        self._created_playlists[pid] = {
            "id": pid,
            "title": title,
            "description": description,
            "privacy": privacy,
            "items": [],
        }
        ref = PlaylistRef(id=pid, url=f"https://www.youtube.com/playlist?list={pid}")
        return ProviderResult(value=ref, calls=[CallRecord(method="playlists.insert", units=50)])

    def add_playlist_item(
        self,
        playlist_id: str,
        video_id: str,
    ) -> ProviderResult[None]:
        if playlist_id in self._created_playlists:
            playlist = self._created_playlists[playlist_id]
        else:
            playlist = next(
                (
                    item
                    for item in self._user_library.get("playlists", [])
                    if item.get("id", item.get("playlist_id")) == playlist_id
                ),
                None,
            )

        if playlist is None:
            raise ValueError(f"Playlist not found: {playlist_id}")

        playlist.setdefault("items", []).append(video_id)

        return ProviderResult(
            value=None,
            calls=[CallRecord(method="playlistItems.insert", units=50)],
        )
