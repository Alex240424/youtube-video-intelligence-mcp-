import httpx
import pytest

from yt_mcp.providers.live import YouTubeProvider, BASE_URL


def create_provider(handler):
    client = httpx.Client(
        base_url=BASE_URL,
        transport=httpx.MockTransport(handler),
    )
    return YouTubeProvider(
        api_key="test-api-key",
        oauth_token="test-oauth-token",
        client=client,
    )


def make_error_response(request, status_code, reason):
    return httpx.Response(
        status_code,
        json={
            "error": {
                "errors": [{"reason": reason}]
            }
        },
        request=request,
    )


def test_http_401_maps_to_auth_expired():
    def handler(request):
        return make_error_response(request, 401, "authError")

    provider = create_provider(handler)

    try:
        with pytest.raises(RuntimeError, match="AUTH_EXPIRED"):
            provider._request("GET", "videos", {"id": "video-1"})
    finally:
        provider._client.close()


def test_http_403_maps_to_insufficient_scope():
    def handler(request):
        return make_error_response(request, 403, "forbidden")

    provider = create_provider(handler)

    try:
        with pytest.raises(RuntimeError, match="INSUFFICIENT_SCOPE"):
            provider._request("GET", "videos", {"id": "video-1"})
    finally:
        provider._client.close()


def test_http_403_quota_exceeded_maps_correctly():
    def handler(request):
        return make_error_response(request, 403, "quotaExceeded")

    provider = create_provider(handler)

    try:
        with pytest.raises(RuntimeError, match="QUOTA_EXCEEDED"):
            provider._request("GET", "videos", {"id": "video-1"})
    finally:
        provider._client.close()


def test_http_429_maps_to_rate_limited(monkeypatch):
    monkeypatch.setattr("yt_mcp.providers.live.time.sleep", lambda _: None)

    request_count = 0

    def handler(request):
        nonlocal request_count
        request_count += 1
        return make_error_response(request, 429, "rateLimitExceeded")

    provider = create_provider(handler)

    try:
        with pytest.raises(RuntimeError, match="RATE_LIMITED"):
            provider._request("GET", "videos", {"id": "video-1"})

        assert request_count >= 1
    finally:
        provider._client.close()


def test_network_failure_maps_to_api_unavailable(monkeypatch):
    monkeypatch.setattr("yt_mcp.providers.live.time.sleep", lambda _: None)

    def handler(request):
        raise httpx.ConnectError(
            "simulated connection failure",
            request=request,
        )

    provider = create_provider(handler)

    try:
        with pytest.raises(RuntimeError, match="API_UNAVAILABLE"):
            provider._request("GET", "videos", {"id": "video-1"})
    finally:
        provider._client.close()
