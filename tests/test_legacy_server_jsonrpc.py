
import io
import json

import pytest

from youtube_mcp.server import MCPServer


class StubRegistry:
    def get_tool_definitions(self):
        return []

    def dispatch(self, name, arguments):
        raise RuntimeError("Simulated internal failure")


class StubServer(MCPServer):
    def __init__(self, should_raise=False):
        self.registry = StubRegistry()
        self.should_raise = should_raise

    def handle_jsonrpc(self, request):
        if self.should_raise:
            raise RuntimeError("Simulated internal failure")

        return super().handle_jsonrpc(request)


def run_input(monkeypatch, server, input_text):
    output = io.StringIO()
    monkeypatch.setattr("sys.stdin", io.StringIO(input_text))
    monkeypatch.setattr("sys.stdout", output)

    server.run_stdio()

    return [
        json.loads(line)
        for line in output.getvalue().splitlines()
        if line.strip()
    ]


def test_notification_does_not_receive_response(monkeypatch):
    request = {
        "jsonrpc": "2.0",
        "method": "notifications/initialized",
    }

    responses = run_input(monkeypatch, StubServer(), json.dumps(request))

    assert responses == []


def test_ping_returns_empty_result():
    response = MCPServer().handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "ping",
    })

    assert response["id"] == 1
    assert response["result"] == {}


def test_prompts_get_returns_prompt_message():
    response = MCPServer().handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "prompts/get",
        "params": {
            "name": "curate_playlist_from_video",
            "arguments": {"video": "dQw4w9WgXcQ"},
        },
    })

    assert response["id"] == 2
    assert "messages" in response["result"]


def test_prompts_get_rejects_invalid_arguments():
    response = MCPServer().handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "prompts/get",
        "params": {
            "name": "unknown_prompt",
            "arguments": {},
        },
    })

    assert response["error"]["code"] == -32602


def test_non_dict_params_return_invalid_params():
    response = MCPServer().handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/list",
        "params": [],
    })

    assert response["error"]["code"] == -32602


def test_malformed_json_returns_parse_error(monkeypatch):
    responses = run_input(monkeypatch, StubServer(), '{"jsonrpc":')

    assert len(responses) == 1
    assert responses[0]["error"]["code"] == -32700
    assert responses[0]["id"] is None


def test_internal_error_preserves_request_id(monkeypatch):
    request = {
        "jsonrpc": "2.0",
        "id": 42,
        "method": "tools/call",
        "params": {"name": "test", "arguments": {}},
    }

    responses = run_input(
        monkeypatch,
        StubServer(should_raise=True),
        json.dumps(request),
    )

    assert len(responses) == 1
    assert responses[0]["id"] == 42
    assert responses[0]["error"]["code"] == -32603


@pytest.mark.parametrize("payload", [[], "hello", 123, None])
def test_non_object_json_returns_invalid_request(monkeypatch, payload):
    responses = run_input(monkeypatch, StubServer(), json.dumps(payload))

    assert len(responses) == 1
    assert responses[0]["error"]["code"] == -32600


def test_invalid_jsonrpc_version_returns_invalid_request(monkeypatch):
    request = {
        "jsonrpc": "1.0",
        "id": 1,
        "method": "ping",
    }

    responses = run_input(monkeypatch, StubServer(), json.dumps(request))

    assert len(responses) == 1
    assert responses[0]["error"]["code"] == -32600


def test_notification_internal_error_does_not_return_response(monkeypatch):
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {"name": "test", "arguments": {}},
    }

    responses = run_input(
        monkeypatch,
        StubServer(should_raise=True),
        json.dumps(request),
    )

    assert responses == []
