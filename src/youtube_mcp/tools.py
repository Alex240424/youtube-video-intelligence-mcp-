"""MCP tool handlers, JSON Schema definitions, and execution routing (Task T-24, IF-2..5, FR-0.2)."""

from __future__ import annotations

import traceback
from collections import Counter
from typing import Any, Callable, Dict, List, Optional

from jsonschema import Draft202012Validator

from youtube_mcp.cache import MemoryCache
from youtube_mcp.engagement import analyze_user_engagement, compare_engagement_periods
from youtube_mcp.models import (
    Channel,
    DomainError,
    ErrorCode,
    PlaylistConstraints,
    Proposal,
    QuotaStatus,
    ToolResponse,
    Video,
)
from youtube_mcp.playlist_planner import (
    build_playlist_proposal,
    select_playlist_videos,
)
from youtube_mcp.proposal_store import ProposalStore
from youtube_mcp.provider_interface import VideoDataProvider
from youtube_mcp.quota_guard import QuotaGuard
from youtube_mcp.recommendation import (
    build_user_taste_profile,
    recommend_videos_from_profile,
)
from youtube_mcp.similarity import (
    rank_similar_channels,
    rank_similar_videos,
)
from youtube_mcp.validator import (
    parse_channel_ref,
    parse_video_ref,
    validate_constraints,
    validate_limit,
    validate_proposal_id,
    validate_scope,
)


class ToolRegistry:
    """Registry managing tool schemas, validation, execution, and standard error wrapping."""

    def __init__(
        self,
        provider: VideoDataProvider,
        quota_guard: Optional[QuotaGuard] = None,
        cache: Optional[MemoryCache] = None,
        proposal_store: Optional[ProposalStore] = None,
    ):
        self.provider = provider
        self.quota_guard = quota_guard or QuotaGuard()
        self.cache = cache or MemoryCache()
        self.proposal_store = proposal_store or ProposalStore()

        self._provider_accounts_quota = callable(
            getattr(self.provider, "set_quota_guard", None)
        )
        if self._provider_accounts_quota:
            self.provider.set_quota_guard(self.quota_guard)

    def _provider_call(
        self,
        call_plan: Dict[str, int],
        callback: Any,
        reservation_id: Optional[str] = None,
    ) -> Any:
        """Reserve quota and account for provider calls exactly once.

        Live providers charge individual HTTP attempts themselves.
        Fake and recorded providers are charged using the estimated call plan.
        """
        owns_reservation = reservation_id is None
        active_id = (
            self.quota_guard.reserve_budget(call_plan)
            if owns_reservation
            else reservation_id
        )

        try:
            with self.quota_guard.activate_reservation(active_id):
                if not self._provider_accounts_quota:
                    for method_name, count in call_plan.items():
                        for _ in range(count):
                            self.quota_guard.charge_attempt(method_name)

                return callback()
        finally:
            if owns_reservation:
                self.quota_guard.release_reservation(active_id)

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Return MCP tools list with JSON Schema definitions (IF-3)."""
        definitions = [
            {
                "name": "get_video_details",
                "description": "Fetch normalized metadata, tags, duration, and channel details for a video.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "video": {
                            "type": "string",
                            "description": "YouTube video URL (e.g. https://youtu.be/...) or 11-character video ID.",
                        }
                    },
                    "required": ["video"],
                },
            },
            {
                "name": "find_similar_videos",
                "description": "Find videos topically and structurally similar to a seed video using TF-IDF and metadata vectors (FR-1).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "video": {
                            "type": "string",
                            "description": "Seed video URL or 11-char ID.",
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of results to return (1-50, default 10).",
                            "default": 10,
                        },
                    },
                    "required": ["video"],
                },
            },
            {
                "name": "find_similar_channels",
                "description": "Find channels similar to a given channel handle, URL, or channel ID (FR-2).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "channel": {
                            "type": "string",
                            "description": "Channel URL, @handle, or channel ID (UC...).",
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of channels to return (1-50, default 10).",
                            "default": 10,
                        },
                    },
                    "required": ["channel"],
                },
            },
            {
                "name": "recommend_videos",
                "description": "Recommend videos based on the authorized user's liked videos, subscriptions, and playlists (FR-3).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "limit": {
                            "type": "integer",
                            "description": "Maximum recommendations to return (1-50, default 10).",
                            "default": 10,
                        }
                    },
                },
            },
            {
                "name": "analyze_engagement",
                "description": "Analyze user library for top channels, top categories, temporal trends, and duration distribution (FR-4).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "scope": {
                            "type": "string",
                            "enum": ["all", "likes", "subscriptions", "playlists"],
                            "description": "Activity scope to analyze (default 'all').",
                            "default": "all",
                        },
                        "granularity": {
                            "type": "string",
                            "enum": ["monthly", "weekly"],
                            "description": "Trend aggregation granularity (default 'monthly').",
                            "default": "monthly",
                        },
                    },
                },
            },
            {
                "name": "plan_playlist",
                "description": "Plan a tailored playlist satisfying hard duration and topic constraints (read-only; does not write to YouTube) (FR-5.1..5.7).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "topic": {
                            "type": "string",
                            "description": "Curricular or learning topic for the playlist.",
                        },
                        "total_minutes": {
                            "type": "integer",
                            "description": "Desired total playlist runtime in minutes.",
                        },
                        "max_video_minutes": {
                            "type": "integer",
                            "description": "Maximum runtime allowed for any individual video.",
                        },
                        "language": {
                            "type": "string",
                            "description": "Preferred video language code (default 'en').",
                            "default": "en",
                        },
                    },
                    "required": ["topic", "total_minutes", "max_video_minutes"],
                },
            },
            {
                "name": "create_playlist",
                "description": "Create a previously planned playlist in the user's YouTube account (ONLY write tool; requires proposal confirmation) (FR-5.8..5.12).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "proposal_id": {
                            "type": "string",
                            "description": "Proposal ID returned by plan_playlist (e.g. prop_...).",
                        },
                        "confirmed": {
                            "type": "boolean",
                            "description": "Explicit human confirmation flag. Must be true.",
                        },
                    },
                    "required": ["proposal_id", "confirmed"],
                },
            },
            {
                "name": "analyze_playlist",
                "description": "Produce a statistical summary (duration spread, channel diversity) for a proposal or playlist (SK-1.6).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "proposal_id": {
                            "type": "string",
                            "description": "ID of proposal to analyze.",
                        }
                    },
                    "required": ["proposal_id"],
                },
            },
            {
                "name": "get_quota_status",
                "description": "Retrieve current daily quota budget, spend, and estimated remaining units (FR-0.3, NFR-QUO-1).",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                },
            },
        ]

        # Keep the advertised schemas and runtime validation rules aligned.
        # JSON Schema otherwise permits unknown object properties by default.
        for definition in definitions:
            schema = definition.get("inputSchema", {})
            schema.setdefault("additionalProperties", False)

        return definitions

    def _validate_arguments(
        self,
        tool_name: str,
        arguments: Any,
    ) -> Optional[Dict[str, Any]]:
        """Validate tool arguments against the advertised Draft 2020-12 schema."""
        definition = next(
            (
                item
                for item in self.get_tool_definitions()
                if item["name"] == tool_name
            ),
            None,
        )

        if definition is None:
            return {
                "code": ErrorCode.VALIDATION_ERROR.value,
                "message": "Tool schema not found.",
                "retryable": False,
                "details": {"field": "arguments"},
            }

        schema = definition["inputSchema"]
        error = next(
            Draft202012Validator(schema).iter_errors(arguments),
            None,
        )

        if error is None:
            return None

        path = list(error.absolute_path)

        if error.validator == "required" and isinstance(error.instance, dict):
            missing = next(
                (
                    field
                    for field in error.schema.get("required", [])
                    if field not in error.instance
                ),
                None,
            )
            if missing is not None:
                path.append(missing)

        elif (
            error.validator == "additionalProperties"
            and isinstance(error.instance, dict)
        ):
            allowed = error.schema.get("properties", {})
            unexpected = [
                key for key in error.instance if key not in allowed
            ]
            if unexpected:
                path.append(sorted(unexpected, key=str)[0])

        field = ".".join(map(str, path)) or "arguments"

        return {
            "code": ErrorCode.VALIDATION_ERROR.value,
            "message": f"Invalid parameter ({error.validator}).",
            "retryable": False,
            "details": {
                "field": field,
                "validator": error.validator,
            },
        }


    def dispatch(self, tool_name: str, arguments: Dict[str, Any]) -> ToolResponse:
        """Route tool invocation with validation, quota estimation, and error mapping."""
        handler_name = f"_handle_{tool_name}"
        handler = getattr(self, handler_name, None)

        if not handler:
            return ToolResponse(
                ok=False,
                error={
                    "code": ErrorCode.VALIDATION_ERROR.value,
                    "message": f"Unknown tool: '{tool_name}'",
                    "retryable": False,
                },
                quota=self.quota_guard.get_status(),
            )

        try:
            validation_error = self._validate_arguments(tool_name, arguments)
            if validation_error is not None:
                return ToolResponse(
                    ok=False,
                    error=validation_error,
                    quota=self.quota_guard.get_status(),
                )

            data = handler(arguments)
            return ToolResponse(
                ok=True,
                data=data,
                quota=self.quota_guard.get_status(),
            )
        except DomainError as de:
            return ToolResponse(
                ok=False,
                error=de.to_dict(),
                quota=self.quota_guard.get_status(),
            )
        except Exception as e:
            return ToolResponse(
                ok=False,
                error={
                    "code": ErrorCode.INTERNAL_ERROR.value,
                    "message": str(e),
                    "retryable": False,
                    "details": {"traceback": traceback.format_exc()},
                },
                quota=self.quota_guard.get_status(),
            )

    # ---------------- Tool Handlers ----------------


    def _handle_get_video_details(self, args: Dict[str, Any]) -> Dict[str, Any]:
        video_id = parse_video_ref(args.get("video"))

        # Check Cache
        cached = self.cache.get(
            "get_video_details",
            {"video_id": video_id},
        )
        if cached:
            return cached

        # Fetch video details through quota-protected provider call
        videos = self._provider_call(
            {"videos_list": 1},
            lambda: self.provider.get_videos([video_id]),
        )

        if not videos:
            raise DomainError(
                code=ErrorCode.NOT_FOUND_OR_PRIVATE,
                message=f"Video not found or private: '{video_id}'",
                details={"video_id": video_id},
            )

        res = videos[0].model_dump()

        # Cache the result
        self.cache.set(
            "get_video_details",
            {"video_id": video_id},
            res,
        )

        return res


    def _handle_find_similar_videos(self, args: Dict[str, Any]) -> Dict[str, Any]:
        video_id = parse_video_ref(args.get("video"))
        limit = validate_limit(args.get("limit"), default=10)

        # Check Cache
        cached = self.cache.get("find_similar_videos", {"video_id": video_id, "limit": limit})
        if cached:
            return cached

        # Fetch seed metadata
        seed_data = self._handle_get_video_details({"video": video_id})
        seed_video = Video(**seed_data)

        # Candidate discovery: Search by keywords from title/tags (cost = 100)
        query = f"{seed_video.title} {' '.join(seed_video.tags[:3])}"
        candidates = self._provider_call(
            {"search_list": 1, "videos_list": 1},
            lambda: self.provider.search(
                query=query,
                limit=min(50, limit * 2),
            ),
        )

        # Rank candidates
        ranked = rank_similar_videos(seed_video, candidates)
        top_results = ranked[:limit]

        output = {
            "seed": {
                "video_id": seed_video.video_id,
                "title": seed_video.title,
                "channel": seed_video.channel_title,
            },
            "results": [r.model_dump() for r in top_results],
        }

        self.cache.set("find_similar_videos", {"video_id": video_id, "limit": limit}, output)
        return output

    def _handle_find_similar_channels(self, args: Dict[str, Any]) -> Dict[str, Any]:
        kind, channel_ref = parse_channel_ref(args.get("channel"))
        limit = validate_limit(args.get("limit"), default=10)

        # Check Cache
        cached = self.cache.get("find_similar_channels", {"channel_ref": channel_ref, "limit": limit})
        if cached:
            return cached

        # Fetch seed channel
        seed_channel = self._provider_call(
            {"channels_list": 1},
            lambda: self.provider.get_channel(channel_ref),
        )

        # Discover candidate channels by searching topic keywords (cost = 100)
        query = " ".join(seed_channel.topic_keywords[:3]) or seed_channel.title
        related_videos = self._provider_call(
            {"search_list": 1, "videos_list": 1},
            lambda: self.provider.search(query=query, limit=30),
        )

        cand_channel_ids = list(set([v.channel_id for v in related_videos if v.channel_id != seed_channel.channel_id]))
        cand_channels: List[Channel] = []
        for cid in cand_channel_ids[:limit * 2]:
            try:
                ch = self._provider_call(
                    {"channels_list": 1},
                    lambda cid=cid: self.provider.get_channel(cid),
                )
                cand_channels.append(ch)
            except Exception:
                pass

        ranked = rank_similar_channels(seed_channel, cand_channels)
        output = {
            "seed": {
                "channel_id": seed_channel.channel_id,
                "title": seed_channel.title,
                "handle": seed_channel.handle,
            },
            "results": [r.model_dump() for r in ranked[:limit]],
        }

        self.cache.set("find_similar_channels", {"channel_ref": channel_ref, "limit": limit}, output)
        return output

    def _handle_recommend_videos(self, args: Dict[str, Any]) -> Dict[str, Any]:
        limit = validate_limit(args.get("limit"), default=10)

        # Read user likes and playlists (FR-3.1)
        likes = self._provider_call(
            {"videos_list": 1},
            lambda: self.provider.list_user_likes(limit=25),
        )

        profile = build_user_taste_profile(likes)
        known_ids = {item.item_id for item in likes}

        # Search candidates matching taste profile (cost = 100)
        query = " ".join(profile.top_terms[:3])
        candidates = self._provider_call(
            {"search_list": 1, "videos_list": 1},
            lambda: self.provider.search(
                query=query,
                limit=min(50, limit * 2),
            ),
        )

        recommendations = recommend_videos_from_profile(profile, candidates, known_item_ids=known_ids, limit=limit)

        return {
            "taste_profile": {
                "top_terms": profile.top_terms[:5],
                "preferred_channel": profile.preferred_channel_id,
                "average_duration_minutes": round(profile.average_duration_seconds / 60.0, 1),
            },
            "recommendations": [r.model_dump() for r in recommendations],
        }

    def _handle_analyze_engagement(self, args: Dict[str, Any]) -> Dict[str, Any]:
        scope = validate_scope(args.get("scope", "all"))
        granularity = args.get("granularity", "monthly")

        # Fetch user library items
        likes = self._provider_call(
            {"videos_list": 1},
            lambda: self.provider.list_user_likes(limit=50),
        )

        analysis = analyze_user_engagement(likes, granularity=granularity)
        return analysis.model_dump()

    def _handle_plan_playlist(self, args: Dict[str, Any]) -> Dict[str, Any]:
        constraints = validate_constraints(
            topic=args.get("topic"),
            total_minutes=args.get("total_minutes"),
            max_video_minutes=args.get("max_video_minutes"),
            language=args.get("language", "en"),
        )

        # Discover candidate videos (Read-only, 0 writes!)
        candidates = self._provider_call(
            {"search_list": 1, "videos_list": 1},
            lambda: self.provider.search(
                query=constraints.topic,
                limit=50,
            ),
        )

        proposal = build_playlist_proposal(candidates, constraints)
        self.proposal_store.store_proposal(proposal)

        return {
            "proposal_id": proposal.proposal_id,
            "status": proposal.status,
            "total_seconds": proposal.total_seconds,
            "total_minutes": round(proposal.total_seconds / 60.0, 1),
            "video_count": len(proposal.videos),
            "videos": [
                {
                    "video_id": v.video_id,
                    "title": v.title,
                    "channel": v.channel_title,
                    "duration_seconds": v.duration_seconds,
                }
                for v in proposal.videos
            ],
            "constraint_report": proposal.constraint_report.model_dump(),
            "message": "Playlist proposed successfully. Confirmation is required before creation.",
        }

    def _handle_create_playlist(self, args: Dict[str, Any]) -> Dict[str, Any]:
        proposal_id = validate_proposal_id(args.get("proposal_id"))

        # Require an actual JSON boolean true.
        confirmed = args.get("confirmed") is True

        # Atomically validate and claim the proposal before any write.
        proposal = self.proposal_store.claim_write(
            proposal_id,
            confirmed,
        )

        # Reserve the entire write budget atomically before contacting YouTube.
        write_plan = {
            "playlists_insert": 1,
            "playlist_items_insert": len(proposal.videos),
        }

        try:
            reservation_id = self.quota_guard.reserve_budget(write_plan)
        except Exception:
            self.proposal_store.release_write(proposal_id)
            raise

        pl_title = f"{proposal.constraints.topic} - Curated Learning Playlist"
        pl_desc = (
            "Curated by YouTube Intelligence MCP. "
            f"Total duration: {proposal.total_seconds // 60}m."
        )

        added = []
        failed = []

        try:
            # A failed response may mean YouTube created the playlist but
            # the response was lost. Never automatically retry that write.
            try:
                pl_id = self._provider_call(
                    {"playlists_insert": 1},
                    lambda: self.provider.create_playlist(
                        title=pl_title,
                        description=pl_desc,
                    ),
                    reservation_id=reservation_id,
                )
            except Exception:
                self.proposal_store.mark_playlist_creation_unknown(proposal_id)
                raise

            # Persist the confirmed external playlist ID immediately.
            self.proposal_store.record_playlist_created(proposal_id, pl_id)

            for video in proposal.videos:
                try:
                    item_id = self._provider_call(
                        {"playlist_items_insert": 1},
                        lambda video=video: self.provider.add_playlist_item(
                            pl_id,
                            video.video_id,
                        ),
                        reservation_id=reservation_id,
                    )
                    added.append({
                        "video_id": video.video_id,
                        "playlist_item_id": item_id,
                    })
                except Exception as exc:
                    # The item write may have succeeded despite an uncertain
                    # response. Do not automatically retry it.
                    failed.append({
                        "video_id": video.video_id,
                        "error": str(exc),
                    })

            if failed:
                self.proposal_store.mark_partially_created(proposal_id)
            else:
                self.proposal_store.mark_created(proposal_id)

            return {
                "playlist_id": pl_id,
                "url": f"https://www.youtube.com/playlist?list={pl_id}",
                "added_count": len(added),
                "failed_count": len(failed),
                "added": added,
                "failed": failed,
            }

        except Exception:
            # Once the external playlist may exist, block another attempt.
            current = self.proposal_store.get_and_validate(
                proposal_id,
                confirmed=True,
                allow_created=True,
            )
            if current.status == "proposed" and current.playlist_id:
                self.proposal_store.mark_partially_created(proposal_id)
            raise

        finally:
            self.quota_guard.release_reservation(reservation_id)

    def _handle_analyze_playlist(self, args: Dict[str, Any]) -> Dict[str, Any]:
        proposal_id = validate_proposal_id(args.get("proposal_id"))
        proposal = self.proposal_store.get_and_validate(proposal_id, confirmed=True, allow_created=True)

        videos = proposal.videos
        durations = [v.duration_seconds for v in videos if v.duration_seconds]
        channels = Counter([v.channel_title for v in videos])

        return {
            "proposal_id": proposal_id,
            "total_duration_minutes": round(proposal.total_seconds / 60.0, 1),
            "video_count": len(videos),
            "channels_represented": dict(channels),
            "min_video_minutes": round(min(durations) / 60.0, 1) if durations else 0,
            "max_video_minutes": round(max(durations) / 60.0, 1) if durations else 0,
            "mean_video_minutes": round(sum(durations) / len(durations) / 60.0, 1) if durations else 0,
        }

    def _handle_get_quota_status(self, args: Dict[str, Any]) -> Dict[str, Any]:
        status = self.quota_guard.get_status()
        return status.model_dump()
