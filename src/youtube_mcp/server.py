"""MCP Server core implementing JSON-RPC 2.0 protocol over stdio and HTTP (Task T-25, IF-2..6)."""

from __future__ import annotations

import json
import sys
from typing import Any, Dict, Optional

from youtube_mcp.cache import MemoryCache
from youtube_mcp.models import ToolResponse
from youtube_mcp.proposal_store import ProposalStore
from youtube_mcp.provider_interface import VideoDataProvider
from youtube_mcp.quota_guard import QuotaGuard
from youtube_mcp.recorded_provider import RecordedProvider
from youtube_mcp.tools import ToolRegistry

SERVER_NAME = "youtube-video-intelligence-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"


class MCPServer:
    """Model Context Protocol (MCP) server managing JSON-RPC 2.0 lifecycle and transports."""

    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
        provider: Optional[VideoDataProvider] = None,
    ):
        if tool_registry:
            self.registry = tool_registry
        else:
            p = provider or RecordedProvider()
            q = QuotaGuard()
            c = MemoryCache()
            ps = ProposalStore()
            self.registry = ToolRegistry(p, q, c, ps)

    def handle_jsonrpc(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatch incoming JSON-RPC 2.0 request and return structured response."""
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "serverInfo": {
                        "name": SERVER_NAME,
                        "version": SERVER_VERSION,
                    },
                    "capabilities": {
                        "tools": {},
                        "resources": {},
                        "prompts": {},
                    },
                },
            }

        elif method == "tools/list":
            tools = self.registry.get_tool_definitions()
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": tools},
            }

        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            resp: ToolResponse = self.registry.dispatch(tool_name, arguments)

            # Format in standard MCP tool call content shape
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": resp.model_dump_json(indent=2),
                        }
                    ],
                    "isError": not resp.ok,
                },
            }

        elif method == "resources/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "resources": [
                        {
                            "uri": "resource://skills/video-to-playlist",
                            "name": "video-to-playlist",
                            "description": "5-step workflow skill to curate, confirm, and analyze a YouTube playlist.",
                            "mimeType": "text/markdown",
                        }
                    ]
                },
            }

        elif method == "resources/read":
            uri = params.get("uri")
            if uri == "resource://skills/video-to-playlist":
                skill_content = (
                    "# video-to-playlist skill\n"
                    "1. Summarise the video using get_video_details.\n"
                    "2. Find similar videos using find_similar_videos.\n"
                    "3. Propose a playlist using plan_playlist and STOP for user confirmation.\n"
                    "4. If confirmed, call create_playlist.\n"
                    "5. Output closing analysis using analyze_playlist."
                )
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "contents": [
                            {
                                "uri": uri,
                                "mimeType": "text/markdown",
                                "text": skill_content,
                            }
                        ]
                    },
                }

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32602,
                    "message": f"Unknown resource URI: {uri}",
                },
            }

        elif method == "prompts/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "prompts": [
                        {
                            "name": "curate_playlist_from_video",
                            "description": "Run the video-to-playlist curation workflow.",
                            "arguments": [
                                {
                                    "name": "video",
                                    "description": "Seed video URL or ID",
                                    "required": True,
                                }
                            ],
                        }
                    ]
                },
            }

        # Unknown method
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": -32601,
                "message": f"Method not found: '{method}'",
            },
        }

    def run_stdio(self) -> None:
        """Run server over standard input and standard output."""
        sys.stderr.write(f"[{SERVER_NAME}] Starting MCP Server on stdio...\n")
        sys.stderr.flush()

        for line in sys.stdin:
            line_str = line.strip()
            if not line_str:
                continue

            try:
                request = json.loads(line_str)
                response = self.handle_jsonrpc(request)
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
            except Exception as e:
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {e}"},
                }
                sys.stdout.write(json.dumps(err_resp) + "\n")
                sys.stdout.flush()


def main():
    server = MCPServer()
    server.run_stdio()


if __name__ == "__main__":
    main()
