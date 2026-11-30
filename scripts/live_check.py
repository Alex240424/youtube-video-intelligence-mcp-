"""Opt-in live public metadata contract check; at most configured retry count (3) calls."""
import os
from yt_mcp.providers.live import YouTubeProvider
from yt_mcp.tools.registry import ToolRegistry
from yt_mcp.services.quota_guard import QuotaGuard
if not os.environ.get('YT_API_KEY'):
    raise SystemExit('YT_API_KEY required for live check')
r = ToolRegistry(YouTubeProvider(), QuotaGuard(3)).dispatch('get_video_details', {'video':os.environ.get('YT_TEST_VIDEO_ID','dQw4w9WgXcQ')})
if not r.ok:
    raise SystemExit(r.error.code.value)
print('Live metadata contract passed; units charged:',r.quota.spent)
