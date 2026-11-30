from __future__ import annotations
import sys
import json
from pathlib import Path

# Force UTF-8 on Windows so emojis render
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "src"))

from youtube_mcp.recorded_provider import RecordedProvider
from youtube_mcp.server import MCPServer

# ANSI colours
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"

TOOLS = [
    {
        "name": "get_video_details",
        "desc": "Fetch normalized metadata for a video",
        "args": [("video", "Video ID or URL", "synth_vid01")],
    },
    {
        "name": "find_similar_videos",
        "desc": "Find videos similar to a seed video (TF-IDF + weighted signals)",
        "args": [
            ("video", "Seed video ID or URL", "synth_vid01"),
            ("limit", "Max results (1-50)", "5"),
        ],
    },
    {
        "name": "find_similar_channels",
        "desc": "Find channels similar to a seed channel",
        "args": [
            ("channel", "Channel handle, URL, or ID", "@syntheticedu"),
            ("limit", "Max results (1-50)", "3"),
        ],
    },
    {
        "name": "recommend_videos",
        "desc": "Recommend videos based on user taste profile",
        "args": [("limit", "Max recommendations (1-50)", "5")],
    },
    {
        "name": "analyze_engagement",
        "desc": "Analyze user library: top channels, categories, trends",
        "args": [
            ("scope", "Scope: all / likes / subscriptions / playlists", "all"),
            ("granularity", "Trend granularity: monthly / weekly", "monthly"),
        ],
    },
    {
        "name": "plan_playlist",
        "desc": "Plan a constraint-driven playlist (read-only, creates a proposal)",
        "args": [
            ("topic", "Topic keyword(s)", "quantum"),
            ("total_minutes", "Target total runtime (minutes)", "30"),
            ("max_video_minutes", "Max individual video length (minutes)", "20"),
            ("language", "Language code", "en"),
        ],
    },
    {
        "name": "create_playlist",
        "desc": "Create a planned playlist in YouTube (requires valid proposal ID + confirmed=true)",
        "args": [
            ("proposal_id", "Proposal ID from plan_playlist (e.g. prop_...)", ""),
            ("confirmed", "Must be 'true' to proceed", "true"),
        ],
    },
    {
        "name": "analyze_playlist",
        "desc": "Statistical summary of a created/planned playlist",
        "args": [("proposal_id", "Proposal ID from plan_playlist", "")],
    },
    {
        "name": "get_quota_status",
        "desc": "Show daily quota budget, units spent, and remaining",
        "args": [],
    },
]


def banner():
    print(f"\n{BOLD}{CYAN}{'=' * 62}{RESET}")
    print(f"{BOLD}{CYAN}  🎬  YouTube Video Intelligence MCP — Visual Console{RESET}")
    print(f"{BOLD}{CYAN}{'=' * 62}{RESET}")
    print(f"{DIM}  Using fixture data (offline, 0 quota). Type 'q' to quit.{RESET}\n")


def print_menu():
    print(f"\n{BOLD}  Available Tools:{RESET}")
    for i, tool in enumerate(TOOLS, 1):
        print(f"  {YELLOW}{i:2}.{RESET} {BOLD}{tool['name']}{RESET}")
        print(f"      {DIM}{tool['desc']}{RESET}")
    print(f"\n  {YELLOW} 0.{RESET} Exit\n")


def coerce(key: str, value: str):
    """Convert string inputs to correct types."""
    if key in ("limit", "total_minutes", "max_video_minutes"):
        try:
            return int(value)
        except ValueError:
            return value
    if key == "confirmed":
        return value.strip().lower() == "true"
    return value


def pretty_response(result: dict):
    """Print a formatted view of the tool response."""
    ok = result.get("ok", False)
    quota = result.get("quota", {})

    status_tag = f"{GREEN}✅ SUCCESS{RESET}" if ok else f"{RED}❌ ERROR{RESET}"
    print(f"\n  {BOLD}Status:{RESET} {status_tag}")

    if ok:
        data = result.get("data", {})
        print(f"\n  {BOLD}{GREEN}Output Data:{RESET}")
        print(json.dumps(data, indent=4))
    else:
        error = result.get("error", {})
        print(f"\n  {BOLD}{RED}Error:{RESET}")
        print(f"    Code    : {error.get('code', 'UNKNOWN')}")
        print(f"    Message : {error.get('message', '')}")
        if error.get("details"):
            print(f"    Details : {error['details']}")

    if quota:
        spent = quota.get("spent_units", 0)
        remaining = quota.get("remaining_units", 10000)
        print(f"\n  {DIM}📊 Quota: {spent} units spent | {remaining} units remaining{RESET}")


def run():
    server = MCPServer(provider=RecordedProvider())
    last_proposal_id = None

    banner()

    while True:
        print_menu()
        choice = input(f"{CYAN}  Pick a tool (1-{len(TOOLS)}, or 0 to exit): {RESET}").strip()

        if choice in ("0", "q", "quit", "exit"):
            print(f"\n{DIM}  Goodbye!{RESET}\n")
            break

        try:
            idx = int(choice) - 1
            if idx < 0 or idx >= len(TOOLS):
                raise ValueError
        except ValueError:
            print(f"{RED}  Invalid choice. Please enter a number between 0 and {len(TOOLS)}.{RESET}")
            continue

        tool = TOOLS[idx]
        print(f"\n{BOLD}  🔧 Tool: {tool['name']}{RESET}")
        print(f"  {DIM}{tool['desc']}{RESET}\n")

        args = {}
        for key, prompt_text, default in tool["args"]:
            # Auto-fill proposal_id from last plan_playlist result
            if key == "proposal_id" and not default and last_proposal_id:
                default = last_proposal_id

            display_default = f" [{default}]" if default else ""
            raw = input(f"  {YELLOW}{prompt_text}{display_default}: {RESET}").strip()
            if raw == "" and default:
                raw = default
            if raw:
                args[key] = coerce(key, raw)

        print(f"\n  {DIM}Calling {tool['name']}({json.dumps(args)})...{RESET}")

        req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool["name"], "arguments": args},
        }
        res = server.handle_jsonrpc(req)
        result = json.loads(res["result"]["content"][0]["text"])

        # Remember proposal_id for chained calls
        if tool["name"] == "plan_playlist" and result.get("ok"):
            last_proposal_id = result["data"].get("proposal_id")
            if last_proposal_id:
                print(f"\n  {GREEN}💾 Saved proposal_id: {last_proposal_id}{RESET}")
                print(f"  {DIM}(It will auto-fill for create_playlist and analyze_playlist){RESET}")

        pretty_response(result)
        input(f"\n  {DIM}Press Enter to continue...{RESET}")


if __name__ == "__main__":
    run()
