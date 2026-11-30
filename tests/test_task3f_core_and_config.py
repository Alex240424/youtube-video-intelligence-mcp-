from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from unittest.mock import patch
import pytest

from yt_mcp.approval import local_approval, proposal_preview
from yt_mcp.config.config import Config, get_config, load_config
from yt_mcp.core.duration import parse_duration
from yt_mcp.core.identifiers import parse_channel_ref, parse_video_ref
from yt_mcp.core.similarity import (
    compute_tfidf_vectors,
    cosine_similarity,
    score_channel_similarity,
    score_video_similarity,
)
from yt_mcp.models.proposal import Proposal, compute_proposal_hash


def _sample_proposal(*, expired: bool = False) -> Proposal:
    now = datetime.now(timezone.utc)
    expires = now - timedelta(minutes=5) if expired else now + timedelta(minutes=30)
    constraints = {"topic": "quantum", "total_duration_seconds": 1800, "max_video_seconds": 1200}
    videos = [{"id": "dQw4w9WgXcQ", "title": "Intro to Qubits", "duration_seconds": 900}]
    h = compute_proposal_hash("u_test", constraints, [v["id"] for v in videos])
    return Proposal(
        id="prop_123",
        user_ns="u_test",
        title="Quantum Computing Basics",
        constraints=constraints,
        videos=videos,
        total_seconds=900,
        privacy="private",
        constraint_report={},
        content_hash=h,
        created_at=now,
        expires_at=expires,
    )


def test_parse_duration_iso_and_edge_cases():
    assert parse_duration("PT1H2M3S") == 3723
    assert parse_duration("PT45S") == 45
    assert parse_duration("PT10M") == 600
    assert parse_duration("P1DT2H") == 93600
    assert parse_duration(None) is None
    assert parse_duration("") is None
    assert parse_duration("PT0S") is None
    assert parse_duration("not-a-duration") is None


def test_parse_video_ref_formats_and_invalid():
    assert parse_video_ref("dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert parse_video_ref("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert parse_video_ref("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10s") == "dQw4w9WgXcQ"
    assert parse_video_ref("https://www.youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    with pytest.raises(ValueError):
        parse_video_ref("")
    with pytest.raises(ValueError):
        parse_video_ref("https://example.com/not-youtube")


def test_parse_channel_ref_formats_and_invalid():
    uc_id = "UC" + "a" * 22
    assert parse_channel_ref(uc_id) == ("id", uc_id)
    assert parse_channel_ref("@PyTorch") == ("handle", "@PyTorch")
    assert parse_channel_ref("https://www.youtube.com/@PyTorch") == ("handle", "@PyTorch")
    assert parse_channel_ref(f"https://www.youtube.com/channel/{uc_id}") == ("id", uc_id)

    with pytest.raises(ValueError):
        parse_channel_ref("")
    with pytest.raises(ValueError):
        parse_channel_ref("https://www.youtube.com/c/legacyname")


def test_similarity_and_tfidf_scoring():
    vecs = compute_tfidf_vectors([
        {"graph": 2, "neural": 2, "network": 1},
        {"graph": 2, "neural": 1, "message": 2},
        {"cooking": 2, "pasta": 3},
    ])
    assert len(vecs) == 3
    assert cosine_similarity(vecs[0], vecs[1]) > cosine_similarity(vecs[0], vecs[2])
    assert cosine_similarity({}, vecs[0]) == 0.0

    v_weights = {
        "text": 0.4,
        "channel": 0.2,
        "category": 0.15,
        "duration": 0.15,
        "language": 0.1,
    }
    v_score, v_reasons = score_video_similarity(
        seed_id="vid_seed_001",
        seed_channel_id="UC" + "1" * 22,
        seed_category_id="27",
        seed_duration=600,
        seed_language="en",
        cand_id="vid_cand_002",
        cand_channel_id="UC" + "1" * 22,
        cand_category_id="27",
        cand_duration=620,
        cand_language="en",
        s_text=0.8,
        shared_terms=["graph", "neural"],
        weights=v_weights,
    )
    assert 0.0 <= v_score <= 1.0
    assert isinstance(v_reasons, list)

    c_weights = {
        "text": 0.35,
        "topic": 0.25,
        "duration": 0.15,
        "language": 0.1,
        "country": 0.05,
        "subscribers": 0.1,
    }
    c_score, c_reasons = score_channel_similarity(
        s_text=0.75,
        seed_topics=["machine_learning", "optimization"],
        cand_topics=["machine_learning", "linear_algebra"],
        seed_mean_dur=900.0,
        cand_mean_dur=950.0,
        seed_lang="en",
        cand_lang="en",
        seed_country="US",
        cand_country="US",
        seed_subs=100000,
        cand_subs=120000,
        weights=c_weights,
    )
    assert 0.0 <= c_score <= 1.0
    assert isinstance(c_reasons, list)


def test_config_and_approval_helpers(tmp_path, monkeypatch):
    cfg = get_config()
    assert isinstance(cfg, Config)
    assert cfg.quota.costs.list >= 0

    cfg_path = tmp_path / "custom_config.toml"
    cfg_path.write_text('[planner]\ndefault_privacy = "unlisted"\n', encoding="utf-8")
    loaded = load_config(cfg_path)
    assert loaded.planner.default_privacy == "unlisted"

    prop = _sample_proposal(expired=False)
    preview_data = json.loads(proposal_preview(prop))
    assert preview_data["id"] == "prop_123"
    assert preview_data["total_seconds"] == 900

    monkeypatch.setenv("YT_APPROVAL_UI", "unsupported_mode")
    assert local_approval(prop) is False

    monkeypatch.setenv("YT_APPROVAL_UI", "terminal")
    with patch("yt_mcp.approval.terminal_approval", return_value=True) as mock_term:
        assert local_approval(prop) is True
        mock_term.assert_called_once_with(prop)

    from yt_mcp.approval import terminal_approval

    expired_prop = _sample_proposal(expired=True)
    assert terminal_approval(expired_prop) is False
    with patch("yt_mcp.approval.terminal_approval", return_value=False):
        assert local_approval(expired_prop) is False
