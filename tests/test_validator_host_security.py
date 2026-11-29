import pytest

from youtube_mcp.models import DomainError
from youtube_mcp.validator import parse_channel_ref, parse_video_ref


@pytest.mark.parametrize(
    "url",
    [
        "https://youtube.com.evil.test/watch?v=abcdefghijk",
        "https://www.youtube.com.evil.test/watch?v=abcdefghijk",
        "https://notyoutube.com/watch?v=abcdefghijk",
        "https://youtu.be.evil.test/abcdefghijk",
        "https://notyoutu.be/abcdefghijk",
        "https://youtube.com@evil.test/watch?v=abcdefghijk",
    ],
)
def test_video_ref_rejects_untrusted_hosts(url):
    with pytest.raises(DomainError):
        parse_video_ref(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://youtube.com.evil.test/@example",
        "https://notyoutube.com/@example",
        "https://youtube.com@evil.test/@example",
    ],
)
def test_channel_ref_rejects_untrusted_hosts(url):
    with pytest.raises(DomainError):
        parse_channel_ref(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://youtube.com/watch?v=abcdefghijk",
        "https://www.youtube.com/watch?v=abcdefghijk",
        "https://m.youtube.com/watch?v=abcdefghijk",
        "https://youtu.be/abcdefghijk",
        "https://www.youtube.com/embed/abcdefghijk",
        "https://www.youtube.com/shorts/abcdefghijk",
    ],
)
def test_video_ref_accepts_valid_youtube_hosts(url):
    assert parse_video_ref(url) == "abcdefghijk"


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://youtube.com/@example", ("handle", "example")),
        ("https://www.youtube.com/@example", ("handle", "example")),
        ("https://m.youtube.com/channel/UC1234567890123456789012",
         ("id", "UC1234567890123456789012")),
    ],
)
def test_channel_ref_accepts_valid_youtube_hosts(url, expected):
    assert parse_channel_ref(url) == expected


def test_direct_video_id_remains_valid():
    assert parse_video_ref("abcdefghijk") == "abcdefghijk"


def test_direct_channel_handle_remains_valid():
    assert parse_channel_ref("@example") == ("handle", "example")
