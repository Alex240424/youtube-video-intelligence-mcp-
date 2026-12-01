# User guide — canonical v1.3.1

Follow [installation and configuration](../EXECUTION_GUIDE.md) first. Use absolute interpreter/source/config paths and `-m yt_mcp.server` in Claude Desktop; start recorded mode before live mode. Preserve other MCP entries. No OAuth or YouTube key is needed offline. Live public reads need a restricted API key; private library reads require OAuth, creation requires write authorization. Reuse the existing Google project. Do not paste keys/tokens into chat or source. `get_quota_status` is read-only and does not refresh tokens; a subsequent authorized request can refresh automatically. If refresh fails, reauthorize locally and restart.

| Example user request | Canonical tool parameters |
|---|---|
| Find five related videos | `find_similar_videos(video, max_results=5)` |
| Find five related channels | `find_similar_channels(channel, max_results=5)` |
| Recommend from my library | `recommend_videos(max_results=5)` |
| Compare engagement | `analyze_engagement(scope="all", bucket="month", period_a={start,end}, period_b={start,end})` |
| Plan 30 min English playlist | `plan_playlist(topic, total_duration_seconds=1800, max_video_seconds=1200, min_video_seconds=120, language="en", privacy="private")` |

The date intervals are half-open; timestamps correspond to library actions, not watched history. Unknown language/durations and truncated coverage are reported. Results are metadata-based; scores do not prove teaching quality or spoken language. A search can return fewer than requested.

## Approval and failure

Review title, ordered videos, duration, constraints, privacy and expiry. If satisfied, tell the client to create the exact proposal. The tool takes `proposal_id` and `confirmation_token` (the content hash); the hash is not authorization. With `YT_APPROVAL_UI=desktop`, personally review the trusted Tk dialog and type `APPROVE <proposal_id>` there, never in chat. Close/Cancel to decline. No GUI/terminal, expiry, failed constraints or insufficient quota deny creation. After a successful write, `analyze_playlist` can inspect the playlist or stored proposal. A completed matching proposal replay returns its receipt, not another playlist. For partial/unknown outcomes, inspect YouTube and reconcile manually before any new write; a different proposal is not deduplicated by content. Never intentionally induce live write failure to test recovery.

## Troubleshooting

- `INVALID_INPUT`: repair named parameter before retry; malformed seed terminates the product skill.
- `AUTH_REQUIRED`, `AUTH_EXPIRED`, `INSUFFICIENT_SCOPE`: use local auth CLI, only authorize what is needed.
- `SIGNUP_REQUIRED`: create a YouTube channel before playlist creation.
- `BUDGET_INSUFFICIENT` or `QUOTA_EXCEEDED`: reduce request scope or wait for Pacific midnight reset; not a reason to create another cloud project.
- `API_UNAVAILABLE`/`RATE_LIMITED`: retry read later; no automatic non-idempotent write retry.
- `CONSTRAINTS_UNSATISFIABLE`: revise constraints explicitly, never silently relax them.

Full machine-readable schemas: [API reference](api.md). For evaluation use recorded scripts; live pilot is optional and budget-bounded. Do not run redundant real writes.
