"""RecordedProvider replaying sanitised fixtures for offline CI testing (Task T-19, IF-13, TQ-5)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from youtube_mcp.fake_provider import FakeProvider
from youtube_mcp.models import Channel, UserItem, Video


class RecordedProvider(FakeProvider):
    """Offline provider that loads sanitised recorded fixtures from tests/fixtures."""

    def __init__(self, fixtures_dir: Optional[Path] = None):
        super().__init__()
        if fixtures_dir is None:
            # Default to tests/fixtures relative to project root
            fixtures_dir = Path(__file__).resolve().parent.parent.parent / "tests" / "fixtures"

        self.fixtures_dir = fixtures_dir
        self._load_fixtures()

    def _load_fixtures(self) -> None:
        vid_file = self.fixtures_dir / "synthetic_videos.json"
        if vid_file.exists():
            with open(vid_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data:
                    self.add_video(Video(**item))

        chan_file = self.fixtures_dir / "synthetic_channels.json"
        if chan_file.exists():
            with open(chan_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data:
                    self.add_channel(Channel(**item))

        lib_file = self.fixtures_dir / "synthetic_user_library.json"
        if lib_file.exists():
            with open(lib_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data.get("likes", []):
                    self.user_likes.append(UserItem(**item))
                for item in data.get("subscriptions", []):
                    self.user_subscriptions.append(Channel(**item))
                self.user_playlists = data.get("playlists", [])
                for pl in self.user_playlists:
                    self.created_playlists[pl["playlist_id"]] = {
                        "title": pl["title"],
                        "description": pl.get("description", ""),
                        "privacy": "public",
                        "items": pl.get("items", []),
                    }
