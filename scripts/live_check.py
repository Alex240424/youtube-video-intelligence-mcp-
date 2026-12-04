"""Scheduled/manual public metadata contract; at most three local list credits."""
import os
from yt_mcp.providers.live import YouTubeProvider
from yt_mcp.tools.registry import ToolRegistry
from yt_mcp.services.quota_guard import QuotaGuard


def main():
    key = os.environ.get("YT_API_KEY", "").strip()
    if not key:
        raise SystemExit("YT_API_KEY required for live check; no request made")
    # Explicit empty OAuth token prevents loading private local account state.
    provider = YouTubeProvider(api_key=key, oauth_token="")
    try:
        response = ToolRegistry(provider, QuotaGuard(3)).dispatch(
            "get_video_details", {"video": os.environ.get("YT_TEST_VIDEO_ID", "dQw4w9WgXcQ")})
        if not response.ok:
            raise SystemExit(response.error.code.value)
        print("Live metadata contract passed; local credits charged:", response.quota.spent)
    finally:
        provider._client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
