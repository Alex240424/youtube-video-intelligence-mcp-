"""Core pure functions conforming to Layer 4 (NFR-TST-2, DR-1)."""

from yt_mcp.core.identifiers import parse_video_ref, parse_channel_ref
from yt_mcp.core.duration import parse_duration
from yt_mcp.core.text import (
    tokenize,
    build_video_document,
    build_channel_document,
    build_queries,
)
from yt_mcp.core.similarity import (
    compute_tfidf_vectors,
    cosine_similarity,
    score_video_similarity,
    score_channel_similarity,
)
from yt_mcp.core.planner import select_playlist
from yt_mcp.core.engagement import (
    compute_engagement_summary,
    compare_engagement_periods,
)

__all__ = [
    "parse_video_ref",
    "parse_channel_ref",
    "parse_duration",
    "tokenize",
    "build_video_document",
    "build_channel_document",
    "build_queries",
    "compute_tfidf_vectors",
    "cosine_similarity",
    "score_video_similarity",
    "score_channel_similarity",
    "select_playlist",
    "compute_engagement_summary",
    "compare_engagement_periods",
]
