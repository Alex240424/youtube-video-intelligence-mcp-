import io
import json

import pytest

from yt_mcp.server import MCPServer


class StubServer(MCPServer):
    def __init__(self, should_raise=False):
        self.should_raise = should_raise
        self.received = []

    def handle_jsonrpc(self, request):
        self.received.append(request)

        if self.should_raise:
            raise RuntimeError("Simulated internal failure")

        if isinstance(request, dict) and "id" not in request:
            return None

        return {
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "result": {"ok": True},
        }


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


def test_malformed_json_returns_parse_error(monkeypatch):
    responses = run_input(monkeypatch, StubServer(), '{"jsonrpc":')

    assert len(responses) == 1
    assert responses[0]["error"]["code"] == -32700
    assert responses[0]["id"] is None


def test_internal_error_preserves_request_id(monkeypatch):
    request = {"jsonrpc": "2.0", "id": 42, "method": "test"}
    responses = run_input(
        monkeypatch,
        StubServer(should_raise=True),
        json.dumps(request),
    )

    assert len(responses) == 1
    assert responses[0]["id"] == 42
    assert responses[0]["error"]["code"] == -32603


def test_notification_does_not_receive_response(monkeypatch):
    request = {"jsonrpc": "2.0", "method": "notifications/initialized"}
    responses = run_input(monkeypatch, StubServer(), json.dumps(request))

    assert responses == []


@pytest.mark.parametrize("payload", [[], "hello", 123, None])
def test_non_object_json_returns_invalid_request(monkeypatch, payload):
    responses = run_input(monkeypatch, StubServer(), json.dumps(payload))

    assert len(responses) == 1
    assert responses[0]["id"] is None
    assert responses[0]["error"]["code"] == -32600


@pytest.mark.parametrize(
    "payload",
    [
        {"id": 1, "method": "test"},
        {"jsonrpc": "1.0", "id": 1, "method": "test"},
        {"jsonrpc": "2.0", "id": 1},
        {"jsonrpc": "2.0", "id": 1, "method": 123},
    ],
)
def test_invalid_request_object_returns_invalid_request(monkeypatch, payload):
    responses = run_input(monkeypatch, StubServer(), json.dumps(payload))

    assert len(responses) == 1
    assert responses[0]["error"]["code"] == -32600
