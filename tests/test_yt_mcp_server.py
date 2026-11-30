"""Server and resources tests conforming to SPEC-L6-01, SPEC-L6-10, SPEC-L6-11."""

import json
import unittest
from yt_mcp.server import MCPServer
from yt_mcp.providers.recorded import RecordedProvider


class TestYtMcpServer(unittest.TestCase):
    def setUp(self):
        self.provider = RecordedProvider()
        self.server = MCPServer(provider=self.provider)

    def test_initialize(self):
        req = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
        resp = self.server.handle_jsonrpc(req)
        self.assertEqual(resp["result"]["protocolVersion"], "2024-11-05")
        self.assertIn("capabilities", resp["result"])

    def test_tools_list_conventions(self):
        req = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        resp = self.server.handle_jsonrpc(req)
        tools = resp["result"]["tools"]
        self.assertEqual(len(tools), 9, "Must register exactly 9 tools")

        write_tools = [t for t in tools if not t.get("readOnlyHint", False)]
        self.assertEqual(len(write_tools), 1, "Only create_playlist can be a write tool (IF-4)")
        self.assertEqual(write_tools[0]["name"], "create_playlist")

        # Every description ends with untrusted data disclaimer (SPEC-L6-01)
        for t in tools:
            desc = t.get("description", "")
            self.assertTrue(
                "untrusted data" in desc.lower(),
                f"Tool {t['name']} description missing untrusted data notice",
            )

    def test_resources_list_and_read(self):
        req = {"jsonrpc": "2.0", "id": 3, "method": "resources/list", "params": {}}
        resp = self.server.handle_jsonrpc(req)
        resources = resp["result"]["resources"]
        uris = [r["uri"] for r in resources]

        self.assertIn("skill://video-to-playlist", uris)
        self.assertIn("yt-mcp://errors", uris)
        self.assertIn("yt-mcp://quota-costs", uris)

        # Read error catalog
        read_err_req = {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "resources/read",
            "params": {"uri": "yt-mcp://errors"},
        }
        read_err_resp = self.server.handle_jsonrpc(read_err_req)
        content_text = read_err_resp["result"]["contents"][0]["text"]
        cat = json.loads(content_text)
        self.assertIn("QUOTA_EXCEEDED", cat)
        self.assertIn("SIGNUP_REQUIRED", cat)

        # Read quota costs
        read_q_req = {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "resources/read",
            "params": {"uri": "yt-mcp://quota-costs"},
        }
        read_q_resp = self.server.handle_jsonrpc(read_q_req)
        q_text = read_q_resp["result"]["contents"][0]["text"]
        costs = json.loads(q_text)
        self.assertEqual(costs["search"], 100)
        self.assertEqual(costs["insert"], 50)
        self.assertEqual(costs["list"], 1)

    def test_tool_call_get_video_details(self):
        req = {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {
                "name": "get_video_details",
                "arguments": {"video": "synth_vid01"},
            },
        }
        resp = self.server.handle_jsonrpc(req)
        self.assertFalse(resp["result"]["isError"])
        content_obj = json.loads(resp["result"]["content"][0]["text"])
        self.assertTrue(content_obj["ok"])
        self.assertEqual(content_obj["data"]["summary_basis"], "metadata_only")


if __name__ == "__main__":
    unittest.main()
