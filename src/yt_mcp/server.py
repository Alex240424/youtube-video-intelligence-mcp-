"""MCP Server core implementing JSON-RPC 2.0 protocol over stdio (SPEC-L6-11, ADR-002)."""

from __future__ import annotations

import json
import math
import os
from yt_mcp.approval import local_approval
from yt_mcp import __version__
from pathlib import Path
import sys
from typing import Any, Dict, Optional
from yt_mcp.config import get_config
from yt_mcp.models.envelope import ToolResponse, DEFAULT_NEXT_STEPS, ErrorCode
from yt_mcp.providers.base import Provider
from yt_mcp.providers.fake import FakeProvider
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.providers.live import YouTubeProvider
from yt_mcp.providers.cache import MemoryCache
from yt_mcp.services.quota_guard import QuotaGuard
from yt_mcp.services.persistent_quota import PersistentQuotaGuard
from yt_mcp.services.proposal_store import ProposalStore
from yt_mcp.services.persistent_proposals import PersistentProposalStore
from yt_mcp.tools.registry import ToolRegistry

SERVER_NAME = "youtube-video-intelligence-mcp"
SERVER_VERSION = __version__
PROTOCOL_VERSION = "2024-11-05"


def _valid_request_id(value: Any) -> bool:
    """Accept JSON-RPC IDs without treating booleans as numbers."""
    return (value is None or type(value) in (str, int)
            or (type(value) is float and math.isfinite(value)))


class MCPServer:
    """Model Context Protocol (MCP) server managing JSON-RPC 2.0 lifecycle over stdio."""

    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
        provider: Optional[Provider] = None,
    ):
        if tool_registry:
            self.registry = tool_registry
        else:
            cfg = get_config()
            if provider is not None:
                p = provider
            elif cfg.server.provider == "live":
                p = YouTubeProvider()
            else:
                p = RecordedProvider(os.environ.get("YT_FIXTURES_DIR"))

            # Wrap in cache
            cached_provider = MemoryCache(
                p,
                public_ttl=cfg.cache.public_ttl_seconds,
                private_ttl=cfg.cache.private_ttl_seconds,
                search_ttl=cfg.cache.search_ttl_seconds,
            )
            q = (PersistentQuotaGuard(Path.home() / ".config" / "yt_mcp" / "quota.sqlite3", daily_budget=cfg.quota.daily_budget)
                 if isinstance(p, YouTubeProvider) and provider is None else QuotaGuard(daily_budget=cfg.quota.daily_budget))
            ps = ProposalStore()
            if isinstance(p, YouTubeProvider) and p.token_record and provider is None:
                import hashlib
                ns = hashlib.sha256(p.token_record.session_id().encode()).hexdigest()
                ps = PersistentProposalStore(Path.home() / ".config" / "yt_mcp" / "proposals" / (ns + ".sqlite3"))
            self.registry = ToolRegistry(provider=cached_provider, quota_guard=q, proposal_store=ps, approval=local_approval)

        # Locate root directory for skill files
        self.root_dir = Path(__file__).resolve().parent.parent.parent

    def handle_jsonrpc(self, request: Any) -> Optional[Dict[str, Any]]:
        """Dispatch incoming JSON-RPC 2.0 request and return structured response."""
        if not isinstance(request, dict):
            return {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32600, 'message': 'Invalid request'}}
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        valid_id = _valid_request_id(req_id)
        if request.get('jsonrpc') != '2.0' or not isinstance(method, str) or not valid_id:
            return {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32600, 'message': 'Invalid request'}}
        if 'id' not in request:
            return None  # JSON-RPC notifications never receive responses
        if not isinstance(params, dict):
            return {'jsonrpc':'2.0','id':req_id,'error':{'code':-32602,'message':'Invalid params'}}
        if method == 'ping':
            return {'jsonrpc':'2.0','id':req_id,'result':{}}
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
            if not isinstance(tool_name, str):
                return {'jsonrpc':'2.0','id':req_id,'error':{'code':-32602,'message':'Invalid tool name'}}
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
            resources = [
                {
                    "uri": "skill://video-to-playlist",
                    "name": "video-to-playlist",
                    "description": "5-step workflow skill to curate, confirm, and analyze a YouTube playlist.",
                    "mimeType": "text/markdown",
                },
                {
                    "uri": "skill://local-check",
                    "name": "local-check",
                    "description": "5-step deterministic verification skill.",
                    "mimeType": "text/markdown",
                },
                {
                    "uri": "skill://brain-ingest",
                    "name": "brain-ingest",
                    "description": "Second-brain ingest skill.",
                    "mimeType": "text/markdown",
                },
                {
                    "uri": "skill://brain-refine",
                    "name": "brain-refine",
                    "description": "Second-brain refine skill.",
                    "mimeType": "text/markdown",
                },
                {
                    "uri": "skill://brain-query",
                    "name": "brain-query",
                    "description": "Second-brain query skill.",
                    "mimeType": "text/markdown",
                },
                {
                    "uri": "yt-mcp://errors",
                    "name": "error-catalog",
                    "description": "Error catalog with domain codes and next steps (SPEC-L0-02).",
                    "mimeType": "application/json",
                },
                {
                    "uri": "yt-mcp://quota-costs",
                    "name": "quota-costs",
                    "description": "Current YouTube API quota costs table from configuration.",
                    "mimeType": "application/json",
                },
            ]
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"resources": resources},
            }

        elif method == "resources/read":
            uri = params.get("uri")
            if not isinstance(uri, str) or not uri:
                return {'jsonrpc':'2.0','id':req_id,'error':{'code':-32602,'message':'Invalid resource URI'}}
            if uri.startswith("skill://"):
                skill_name = uri.removeprefix("skill://")
                if skill_name not in {"video-to-playlist", "local-check", "brain-ingest", "brain-refine", "brain-query"}:
                    return {"jsonrpc":"2.0","id":req_id,"error":{"code":-32602,"message":"Unknown skill"}}
                skill_path = self.root_dir / "skills" / skill_name / "SKILL.md"
                if skill_path.is_file():
                    content = skill_path.read_text(encoding="utf-8")
                    return {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "contents": [
                                {
                                    "uri": uri,
                                    "mimeType": "text/markdown",
                                    "text": content,
                                }
                            ]
                        },
                    }
            elif uri == "yt-mcp://errors":
                catalog = {ec.value: DEFAULT_NEXT_STEPS.get(ec, "") for ec in ErrorCode}
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "contents": [
                            {
                                "uri": uri,
                                "mimeType": "application/json",
                                "text": json.dumps(catalog, indent=2),
                            }
                        ]
                    },
                }
            elif uri == "yt-mcp://quota-costs":
                cfg = get_config()
                costs = {
                    "list": cfg.quota.costs.list,
                    "search": cfg.quota.costs.search,
                    "insert": cfg.quota.costs.insert,
                    "daily_budget": cfg.quota.daily_budget,
                    "quota_units_kind": "conservative_local_budget_credits",
                    "google_default_quota_reference": cfg.quota.google_reference.model_dump(),
                }
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "contents": [
                            {
                                "uri": uri,
                                "mimeType": "application/json",
                                "text": json.dumps(costs, indent=2),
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

        elif method == 'prompts/get':
            args = params.get('arguments', {})
            if params.get('name') != 'curate_playlist_from_video' or not isinstance(args, dict) or not isinstance(args.get('video'), str):
                return {'jsonrpc':'2.0','id':req_id,'error':{'code':-32602,'message':'Invalid prompt arguments'}}
            return {'jsonrpc':'2.0','id':req_id,'result':{'messages':[{'role':'user','content':{'type':'text','text':'Run the video-to-playlist skill for this seed reference: '+json.dumps(args['video'])}}]}}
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

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": -32601,
                "message": f"Method not found: '{method}'",
            },
        }

    def run_stdio(self) -> None:
        """Run server over standard input and standard output. All logs go to stderr (SPEC-L6-11)."""
        sys.stderr.write(f"[{SERVER_NAME}] Starting MCP Server v{SERVER_VERSION} (Protocol {PROTOCOL_VERSION}) on stdio...\n")
        sys.stderr.flush()

        for line in sys.stdin:
            line_str = line.strip()
            if not line_str:
                continue

            try:
                request = json.loads(line_str)
            except (ValueError, RecursionError):
                response = {"jsonrpc": "2.0", "id": None,
                            "error": {"code": -32700, "message": "Malformed JSON."}}
            else:
                try:
                    response = self.handle_jsonrpc(request)
                except Exception:
                    # Do not disclose exception details or confuse internal faults
                    # with malformed JSON. Preserve a valid request ID.
                    req_id = request.get('id') if isinstance(request, dict) else None
                    if isinstance(request, dict) and 'id' not in request:
                        continue
                    response = {"jsonrpc": "2.0", "id": req_id if _valid_request_id(req_id) else None,
                                "error": {"code": -32603, "message": "Internal processing error."}}
            if response is not None:
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()


def main():
    server = MCPServer()
    try:
        server.run_stdio()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
