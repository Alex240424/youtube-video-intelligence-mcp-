
"""MCP Server core implementing JSON-RPC 2.0 protocol over stdio."""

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
    """Model Context Protocol server managing JSON-RPC lifecycle and stdio."""

    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
        provider: Optional[VideoDataProvider] = None,
    ):
        if tool_registry is not None:
            self.registry = tool_registry
        else:
            p = provider or RecordedProvider()
            q = QuotaGuard()
            c = MemoryCache()
            ps = ProposalStore()
            self.registry = ToolRegistry(p, q, c, ps)

    def handle_jsonrpc(
        self,
        request: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Dispatch a JSON-RPC request.

        Notifications do not receive responses.
        """

        if not isinstance(request, dict):
            return {
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32600,
                    "message": "Invalid Request",
                },
            }

        # JSON-RPC notifications must never receive responses.
        if "id" not in request:
            return None

        req_id = request["id"]
        method = request.get("method")
        params = request.get("params", {})

        if not isinstance(params, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32602,
                    "message": "Invalid params",
                },
            }

        if method == "ping":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {},
            }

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

            if not isinstance(tool_name, str) or not tool_name:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {
                        "code": -32602,
                        "message": "Invalid tool name",
                    },
                }

            if not isinstance(arguments, dict):
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {
                        "code": -32602,
                        "message": "Tool arguments must be an object",
                    },
                }

            resp: ToolResponse = self.registry.dispatch(
                tool_name,
                arguments,
            )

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
                            "description": (
                                "5-step workflow skill to curate, "
                                "confirm, and analyze a YouTube playlist."
                            ),
                            "mimeType": "text/markdown",
                        }
                    ]
                },
            }

        elif method == "resources/read":
            uri = params.get("uri")

            if not isinstance(uri, str):
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {
                        "code": -32602,
                        "message": "Resource URI must be a string",
                    },
                }

            if uri == "resource://skills/video-to-playlist":
                skill_content = (
                    "# video-to-playlist skill\n"
                    "1. Summarise the video using get_video_details.\n"
                    "2. Find similar videos using find_similar_videos.\n"
                    "3. Propose a playlist using plan_playlist and STOP "
                    "for user confirmation.\n"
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
                            "description": (
                                "Run the video-to-playlist curation workflow."
                            ),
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

        elif method == "prompts/get":
            prompt_name = params.get("name")
            arguments = params.get("arguments", {})

            if (
                prompt_name != "curate_playlist_from_video"
                or not isinstance(arguments, dict)
                or not isinstance(arguments.get("video"), str)
                or not arguments["video"].strip()
            ):
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {
                        "code": -32602,
                        "message": "Invalid prompt arguments",
                    },
                }

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "messages": [
                        {
                            "role": "user",
                            "content": {
                                "type": "text",
                                "text": (
                                    "Run the video-to-playlist skill for "
                                    "this seed reference: "
                                    + json.dumps(arguments["video"])
                                ),
                            },
                        }
                    ]
                },
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": -32601,
                "message": f"Method not found: '{method}'",
            },
        }

    def run_stdio(self) -> None:
        """Run the server over standard input and standard output."""

        sys.stderr.write(
            f"[{SERVER_NAME}] Starting MCP Server "
            f"v{SERVER_VERSION} (Protocol {PROTOCOL_VERSION}) on stdio...\n"
        )
        sys.stderr.flush()

        for line in sys.stdin:
            line_str = line.strip()

            if not line_str:
                continue

            # Parse JSON separately so only malformed JSON gets -32700.
            try:
                request = json.loads(line_str)
            except json.JSONDecodeError:
                error_response = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {
                        "code": -32700,
                        "message": "Parse error",
                    },
                }

                sys.stdout.write(json.dumps(error_response) + "\n")
                sys.stdout.flush()
                continue

            # Validate request ID.
            valid_id = (
                isinstance(request, dict)
                and "id" in request
                and (
                    request["id"] is None
                    or (
                        isinstance(request["id"], (str, int, float))
                        and not isinstance(request["id"], bool)
                    )
                )
            )

            # Validate the JSON-RPC envelope.
            valid_request = (
                isinstance(request, dict)
                and request.get("jsonrpc") == "2.0"
                and isinstance(request.get("method"), str)
                and bool(request["method"])
                and (
                    "params" not in request
                    or isinstance(request["params"], dict)
                )
                and (
                    "id" not in request
                    or valid_id
                )
            )

            if not valid_request:
                error_response = {
                    "jsonrpc": "2.0",
                    "id": (
                        request.get("id")
                        if valid_id
                        else None
                    ),
                    "error": {
                        "code": -32600,
                        "message": "Invalid Request",
                    },
                }

                sys.stdout.write(json.dumps(error_response) + "\n")
                sys.stdout.flush()
                continue

            request_id = request.get("id")
            has_id = "id" in request

            try:
                response = self.handle_jsonrpc(request)

                # Suppress notification responses.
                if response is None:
                    continue

                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()

            except Exception:
                # Notifications never receive error responses either.
                if not has_id:
                    continue

                error_response = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32603,
                        "message": "Internal error",
                    },
                }

                sys.stdout.write(json.dumps(error_response) + "\n")
                sys.stdout.flush()


def main():
    server = MCPServer()
    server.run_stdio()


if __name__ == "__main__":
    main()
