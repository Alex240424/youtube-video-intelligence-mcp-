
"""Playlist planner and creation services conforming to SPEC-L5-06, SPEC-L6-07, and R-1."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional, Sequence
import uuid
from yt_mcp.approval import local_approval
from yt_mcp.config import get_config
from yt_mcp.core.planner import select_playlist
from yt_mcp.core.similarity import compute_tfidf_vectors, cosine_similarity
from yt_mcp.core.text import build_video_document, learning_roadmap, title_topic_overlap, tokenize, topic_tokens
from yt_mcp.models.proposal import Proposal, compute_proposal_hash, thaw
from yt_mcp.models.video import Video
from yt_mcp.providers.base import CallRecord, Provider
from yt_mcp.services.persistent_proposals import get_proposal_store
from yt_mcp.services.proposal_store import ProposalStore


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def plan_playlist_service(
    provider: Provider,
    proposal_store: ProposalStore,
    topic: str,
    total_duration_seconds: int,
    max_video_seconds: int,
    language: str | None = None,
    title: str | None = None,
    unknown_language_policy: str | None = None,
    privacy: str | None = None,
    candidate_video_ids: Sequence[str] | None = None,
    user_ns: str = "anon",
    min_video_seconds: int | None = None,
    default_store: ProposalStore | None = None,
) -> tuple[dict[str, Any], list[CallRecord]]:
    """Plan a constraint-respecting playlist proposal (SPEC-L5-06 Plan Phase).

    Uses PersistentProposalStore via get_proposal_store() when proposal_store is None.
    """
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("INVALID_INPUT: topic must be a non-empty string.")
    proposal_store = proposal_store or default_store or get_proposal_store()
    if not isinstance(user_ns, str) or not user_ns.strip():
        raise ValueError("INVALID_INPUT: user_ns must be a non-empty string.")
    if not _is_strict_int(total_duration_seconds) or total_duration_seconds <= 0:
        raise ValueError("INVALID_INPUT: total_duration_seconds must be a positive integer.")
    if not _is_strict_int(max_video_seconds) or max_video_seconds <= 0:
        raise ValueError("INVALID_INPUT: max_video_seconds must be a positive integer.")
    if min_video_seconds is not None and (not _is_strict_int(min_video_seconds) or min_video_seconds <= 0):
        raise ValueError("INVALID_INPUT: min_video_seconds must be a positive integer.")
    if title is not None and (not isinstance(title, str) or not title.strip()):
        raise ValueError("INVALID_INPUT: title must be a non-empty string when provided.")
    if language is not None and (not isinstance(language, str) or not language.strip()):
        raise ValueError("INVALID_INPUT: language must be a non-empty string when provided.")

    cfg = get_config()
    all_calls: list[CallRecord] = []

    norm_lang = language.strip().lower().split("-")[0] if language is not None else None
    unknown_policy = unknown_language_policy or cfg.planner.unknown_language_policy
    if unknown_policy not in ("exclude", "allow_uncertain", "include_unknown"):
        raise ValueError("INVALID_INPUT: Invalid unknown_language_policy.")

    effective_privacy = privacy or cfg.planner.default_privacy
    if effective_privacy not in ("private", "unlisted", "public"):
        raise ValueError("INVALID_INPUT: privacy must be one of private, unlisted, or public.")

    effective_title = title.strip() if title else f"Playlist: {topic.strip().title()}"
    effective_min = cfg.planner.min_video_seconds if min_video_seconds is None else min_video_seconds
    if effective_min > max_video_seconds:
        raise ValueError("INVALID_INPUT: min_video_seconds exceeds max_video_seconds.")

    pool_ids: dict[str, None] = {}

    if candidate_video_ids:
        cleaned_ids = [vid.strip() for vid in candidate_video_ids if isinstance(vid, str) and vid.strip()]
        pool_ids.update(dict.fromkeys(cleaned_ids[:50]))
        num_searches = 1
    else:
        num_searches = 2

    try:
        s_res = provider.search_videos(topic.strip(), max_results=25, language=norm_lang)
        all_calls.extend(s_res.calls)
        pool_ids.update(dict.fromkeys(s_res.value))
    except (RuntimeError, ValueError) as exc:
        if "NOT_FOUND_OR_PRIVATE" not in str(exc):
            raise

    if num_searches > 1:
        query_tokens = tokenize(topic)
        if query_tokens:
            q2 = f"{topic.strip()} tutorial"
            try:
                s2_res = provider.search_videos(q2, max_results=25, language=norm_lang)
                all_calls.extend(s2_res.calls)
                pool_ids.update(dict.fromkeys(s2_res.value))
            except (RuntimeError, ValueError) as exc:
                if "NOT_FOUND_OR_PRIVATE" not in str(exc):
                    raise

    cand_list = list(pool_ids)[:cfg.planner.max_candidates]

    cand_videos: list[Video] = []
    if cand_list:
        v_res = provider.get_videos(cand_list)
        all_calls.extend(v_res.calls)
        cand_videos = v_res.value

    topic_doc = {t: 1 for t in topic_tokens(topic)}
    cand_docs = [build_video_document(c.title, c.tags, c.description) for c in cand_videos]

    all_docs = [topic_doc] + cand_docs
    all_vecs = compute_tfidf_vectors(all_docs)
    topic_vec = all_vecs[0] if all_vecs else {}

    scored_candidates = []
    for i, c in enumerate(cand_videos):
        c_vec = all_vecs[i + 1] if i + 1 < len(all_vecs) else {}
        coverage = title_topic_overlap(topic, c.title, c.tags)
        title_coverage = title_topic_overlap(topic, c.title)
        relevance = cosine_similarity(topic_vec, c_vec) * 0.5 + coverage * 0.5
        roadmap_mismatch = learning_roadmap(c.title) and not learning_roadmap(topic) and "roadmap" not in topic.lower()
        topic_match = coverage >= cfg.planner.min_topic_coverage and title_coverage > 0 and not roadmap_mismatch
        if not topic_match:
            relevance = 0.0
        scored_candidates.append({
            "id": c.id,
            "title": str(c.title),
            "channel_id": c.channel_id,
            "channel_title": str(c.channel_title),
            "duration_seconds": c.duration_seconds,
            "language": c.language,
            "language_basis": c.language_basis,
            "score": round(relevance, 4),
            "topic_term_coverage": round(coverage, 4),
            "title_term_coverage": round(title_coverage, 4),
            "topic_match": topic_match,
            "roadmap_mismatch": roadmap_mismatch,
        })

    selected, constraint_report = select_playlist(
        candidates=scored_candidates,
        total_seconds=total_duration_seconds,
        max_video_seconds=max_video_seconds,
        language=norm_lang,
        unknown_language_policy=unknown_policy,
        tolerance=cfg.planner.total_tolerance,
        max_candidates=cfg.planner.max_candidates,
        min_video_seconds=effective_min,
        min_relevance=cfg.planner.min_relevance,
    )

    constraint_report["topic"].update({
        "minimum_term_coverage": cfg.planner.min_topic_coverage,
        "excluded_study_roadmaps": sum(v["roadmap_mismatch"] for v in scored_candidates),
        "basis": "metadata_only_title_and_tag_topic_coverage",
        "note": "Lexical relevance is not proof of curriculum quality or spoken content.",
    })
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=cfg.planner.proposal_ttl_seconds)

    constraints_dict = {
        "topic": topic.strip(),
        "total_duration_seconds": total_duration_seconds,
        "max_video_seconds": max_video_seconds,
        "min_video_seconds": effective_min,
        "language": norm_lang,
        "title": effective_title,
        "unknown_language_policy": unknown_policy,
        "privacy": effective_privacy,
    }

    selected = [{k: v for k, v in item.items() if k not in ("topic_match", "roadmap_mismatch")} for item in selected]
    selected_ids = [v["id"] for v in selected]
    content_hash = compute_proposal_hash(user_ns, constraints_dict, selected_ids)
    proposal_id = str(uuid.uuid4())

    proposal = Proposal(
        id=proposal_id,
        user_ns=user_ns,
        created_at=now,
        expires_at=expires_at,
        constraints=constraints_dict,
        videos=selected,
        total_seconds=sum(v["duration_seconds"] for v in selected),
        constraint_report=constraint_report,
        content_hash=content_hash,
        status="proposed",
    )
    proposal_store.save(proposal)

    out_data = {
        "proposal_id": proposal_id,
        "title": effective_title,
        "videos": thaw(selected),
        "total_seconds": proposal.total_seconds,
        "constraint_report": thaw(constraint_report),
        "expires_at": expires_at.isoformat(),
        "requires_user_confirmation": True,
        "estimated_write_cost": cfg.quota.costs.list + cfg.quota.costs.insert * (1 + len(selected)),
        "privacy": effective_privacy,
        "content_hash": content_hash,
    }
    return out_data, all_calls


def create_playlist_service(
    provider: Provider,
    proposal_store: ProposalStore,
    proposal_id: str,
    confirmation_token: str,
    user_ns: str = "anon",
    write_scope_present: bool = False,
    now: datetime | None = None,
    default_store: ProposalStore | None = None,
    approval: Callable[[Proposal], bool] | None = None,
) -> tuple[dict[str, Any], list[CallRecord]]:
    """Execute playlist creation write phase (SPEC-L5-06 Write Phase)."""
    if not isinstance(proposal_id, str) or not proposal_id.strip():
        raise ValueError("INVALID_INPUT: proposal_id must be a non-empty string.")
    if not isinstance(user_ns, str) or not user_ns.strip():
        raise ValueError("INVALID_INPUT: user_ns must be a non-empty string.")
    if not isinstance(confirmation_token, str) or not confirmation_token.strip():
        raise ValueError("PROPOSAL_INVALID: Missing or empty confirmation token.")

    proposal_store = proposal_store or default_store or get_proposal_store()
    cfg = get_config()
    all_calls: list[CallRecord] = []

    proposal = proposal_store.get_and_validate(
        proposal_id=proposal_id,
        user_ns=user_ns,
        confirmation_token=confirmation_token,
        now=now,
        allow_created=True,
        require_token=True,
    )

    if proposal.status == "created":
        return {
            "status": "created",
            "playlist_id": proposal.playlist_id,
            "playlist_url": proposal.playlist_url,
            "created_items": list(thaw(proposal.created_items)),
            "failed_items": list(thaw(proposal.failed_items)),
            "message": "Playlist already created (idempotent).",
            "idempotent": True,
        }, []

    if not write_scope_present:
        raise ValueError("INSUFFICIENT_SCOPE: Missing required write scope (https://www.googleapis.com/auth/youtube.force-ssl). Run: yt-mcp auth --write")

    if proposal.status == "proposed":
        approval_callback = approval if approval is not None else local_approval
        if not approval_callback(proposal):
            raise ValueError("APPROVAL_DENIED: Local approval was declined, timed out, or unavailable.")
        proposal = proposal_store.update_status(proposal_id, "confirmed")

    claimed = proposal_store.claim_write(proposal_id, user_ns, confirmation_token)
    if not claimed:
        latest = proposal_store.get_and_validate(
            proposal_id=proposal_id,
            user_ns=user_ns,
            confirmation_token=confirmation_token,
            now=now,
            allow_created=True,
            require_token=True,
        )
        return {
            "status": "created",
            "playlist_id": latest.playlist_id,
            "playlist_url": latest.playlist_url,
            "created_items": list(thaw(latest.created_items)),
            "failed_items": list(thaw(latest.failed_items)),
            "message": "Playlist already created (idempotent).",
            "idempotent": True,
        }, []

    release_claim = True
    try:
        if proposal.status == "partially_created" or proposal.playlist_creation_unknown:
            raise ValueError("PROPOSAL_INVALID: Previous write requires manual reconciliation.")
        ch_res = provider.get_own_channel()
        all_calls.extend(ch_res.calls)
        if ch_res.value is None:
            return {
                "status": "not_created",
                "error_code": "SIGNUP_REQUIRED",
                "message": "User account does not have a YouTube channel. Create a channel at youtube.com, then retry.",
            }, all_calls

        ids = [v["id"] for v in thaw(proposal.videos)]
        constraints = thaw(proposal.constraints)
        new_created: list[str] = []
        new_failed: list[str] = []
        unknown: list[str] = []
        playlist_id: Optional[str] = None
        playlist_url: Optional[str] = None
        creation_unknown = True
        creation_error: Optional[str] = None

        def persist(status="partially_created"):
            remaining = [vid for vid in ids if vid not in new_created + new_failed + unknown]
            proposal_store.record_progress(
                proposal_id,
                playlist_id,
                playlist_url,
                new_created,
                new_failed,
                status,
                unknown_items=list(unknown),
                not_attempted_items=remaining,
                playlist_creation_unknown=creation_unknown,
                playlist_creation_error=creation_error,
                outcome_schema_version=2,
            )
            return remaining

        def output(status, remaining):
            out = {
                "status": status,
                "playlist_id": playlist_id,
                "playlist_url": playlist_url,
                "created_items": list(new_created),
                "failed_items": list(new_failed),
                "unknown_items": list(unknown),
                "not_attempted_items": remaining,
                "playlist_creation_unknown": creation_unknown,
                "playlist_creation_error": creation_error,
            }
            if status != "created":
                out.update(
                    error_code="PARTIAL_FAILURE",
                    reconciliation_required=True,
                    message="Write incomplete or uncertain. Inspect the actual YouTube account before any further write.",
                )
            return out

        definite = (
            "NOT_FOUND_OR_PRIVATE",
            "INVALID_INPUT",
            "INSUFFICIENT_SCOPE",
            "AUTH_REQUIRED",
            "AUTH_EXPIRED",
            "QUOTA_EXCEEDED",
            "BUDGET_INSUFFICIENT",
            "SIGNUP_REQUIRED",
            "RATE_LIMITED",
        )
        persist("partially_created")
        try:
            marker = f"[yt-mcp:{proposal.id[:8]}]"
            desc = f"Curated playlist on '{constraints.get('topic', '')}'. {marker}"
            ref = provider.create_playlist(
                title=constraints.get("title", "Curated Playlist"),
                description=desc,
                privacy=constraints.get("privacy", cfg.planner.default_privacy),
            )
            all_calls.extend(ref.calls)
            playlist_id, playlist_url = ref.value.id, ref.value.url
            creation_unknown = False
        except Exception as exc:
            creation_error = next((code for code in definite if str(exc).startswith(code + ":")), None)
            if creation_error:
                creation_unknown = False
            if creation_error is None:
                release_claim = False
            return output("partially_created", persist("partially_created")), all_calls

        persist("partially_created")
        for vid in ids:
            unknown.append(vid)
            persist("partially_created")
            try:
                item_res = provider.add_playlist_item(playlist_id=playlist_id, video_id=vid)
                all_calls.extend(item_res.calls)
            except Exception as exc:
                if any(str(exc).startswith(code + ":") for code in definite):
                    unknown.remove(vid)
                    new_failed.append(vid)
                    persist("partially_created")
                    if str(exc).startswith("NOT_FOUND_OR_PRIVATE:"):
                        continue
                release_claim = False
                break
            else:
                unknown.remove(vid)
                new_created.append(vid)
                persist("partially_created")

        status = "created" if (len(new_created) == len(ids) and not unknown and not new_failed) else "partially_created"
        return output(status, persist(status)), all_calls
    finally:
        if release_claim:
            proposal_store.release_write(proposal_id)
