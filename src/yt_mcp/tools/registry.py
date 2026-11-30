"""Tool registry and adapters conforming to Layer 6 (SPEC-L6-01 to SPEC-L6-09)."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from jsonschema import Draft202012Validator
from yt_mcp.auth.scope_manager import READ_SCOPE, WRITE_SCOPE
from yt_mcp.providers.live import YouTubeProvider
from typing import Any, Dict, Optional
from yt_mcp.config import get_config
from yt_mcp.models.envelope import (
    ErrorCode,
    QuotaInfo,
    ToolResponse,
    success_response,
    error_response,
)
from yt_mcp.core.identifiers import parse_video_ref, parse_channel_ref, VIDEO_ID_REGEX
from yt_mcp.providers.recorded import RecordedProvider
import re
from uuid import UUID
from yt_mcp.core.text import tokenize, topic_tokens
from yt_mcp.providers.base import Provider, CallRecord
from yt_mcp.services.quota_guard import QuotaGuard
from yt_mcp.services.proposal_store import ProposalStore
from yt_mcp.models.proposal import write_receipt
from yt_mcp.services.similar_videos import find_similar_videos_service
from yt_mcp.services.similar_channels import find_similar_channels_service, parse_provider_channel_ref
from yt_mcp.services.recommendation import recommend_videos_service
from yt_mcp.services.engagement import analyze_engagement_service
from yt_mcp.services.planner import plan_playlist_service, create_playlist_service
from yt_mcp.services.playlist_analysis import analyze_playlist_service
from yt_mcp.tools.definitions import TOOL_DEFINITIONS


class ToolRegistry:
    """Dispatches tool calls, enforces input validation, wraps results in unified envelopes."""

    def __init__(
        self,
        provider: Provider,
        quota_guard: Optional[QuotaGuard] = None,
        proposal_store: Optional[ProposalStore] = None,
        approval=None,
    ):
        self.provider = provider
        self.quota_guard = quota_guard or QuotaGuard()
        self.proposal_store = proposal_store or ProposalStore()
        self.approval = approval or (lambda proposal: False)
        self._lock = threading.RLock()
        self._reservation = None
        self._spent = 0
        self._hits = 0

    def get_tool_definitions(self) -> list[dict[str, Any]]:
        return list(TOOL_DEFINITIONS)

    def dispatch(self, tool_name: str, arguments: dict[str, Any], user_ns: str = "anon") -> ToolResponse:
        """Route tool invocation to appropriate handler with strict error handling and quota tracking."""
        with self._lock:
            if hasattr(self.provider, "purge_expired"):
                self.provider.purge_expired()
            return self._dispatch(tool_name, arguments, user_ns)

    def _dispatch(self, tool_name, arguments, user_ns):
        definition = next((d for d in TOOL_DEFINITIONS if d['name'] == tool_name), None)
        handler = getattr(self, f"_handle_{tool_name}", None) if definition else None
        if not handler:
            return error_response(
                code=ErrorCode.INVALID_INPUT,
                message=f"Unknown tool '{tool_name}'.",
                field="name",
                next_step="Call tools/list to inspect available tools.",
                quota=QuotaInfo(remaining=self.quota_guard.remaining),
            )

        self._spent = self._hits = 0
        self._active_tool = tool_name
        self._reservation = None
        self._write_attempted = False
        claimed = False
        backend = getattr(self.provider, 'provider', self.provider)
        try:
            err = next(Draft202012Validator(definition['inputSchema']).iter_errors(arguments), None)
            if err:
                field = '.'.join(map(str, err.absolute_path)) or next((k for k in definition['inputSchema'].get('required', []) if isinstance(arguments, dict) and k not in arguments), 'arguments')
                if err.validator == 'required' and isinstance(err.instance, dict):
                    missing = next((k for k in err.schema.get('required', []) if k not in err.instance), None)
                    if missing:
                        field = '.'.join([*map(str, err.absolute_path), missing])
                if err.validator == 'additionalProperties'  and isinstance(err.instance, dict):
                    extra = sorted(set(err.instance) - set(err.schema.get('properties', {})))
                    if extra:
                        field = '.'.join([*map(str, err.absolute_path), extra[0]])
                return error_response(ErrorCode.INVALID_INPUT, f'Invalid parameter ({err.validator}).', field=field, quota=QuotaInfo(remaining=self.quota_guard.remaining))
            for field in ('max_results', 'total_duration_seconds', 'min_video_seconds', 'max_video_seconds'):
                if field in arguments and type(arguments[field]) is not int:
                    return error_response(ErrorCode.INVALID_INPUT, 'Expected an integer.', field=field, quota=QuotaInfo(remaining=self.quota_guard.remaining))
            if 'proposal_id' in arguments:
                try:
                    parsed_id = UUID(arguments['proposal_id'])
                    if parsed_id.version != 4 or str(parsed_id) != arguments['proposal_id']:
                        raise ValueError()
                except ValueError:
                    return error_response(ErrorCode.INVALID_INPUT, 'Expected a canonical UUID4 proposal ID.', field='proposal_id', quota=QuotaInfo(remaining=self.quota_guard.remaining))
            if 'confirmation_token' in arguments and not re.fullmatch(r'[a-f0-9]{64}', arguments['confirmation_token']):
                return error_response(ErrorCode.PROPOSAL_INVALID, 'Invalid confirmation token format.', field='confirmation_token', quota=QuotaInfo(remaining=self.quota_guard.remaining))
            if 'language' in arguments and not re.fullmatch(r'[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', arguments['language']):
                return error_response(ErrorCode.INVALID_INPUT, 'Invalid language tag.', field='language', quota=QuotaInfo(remaining=self.quota_guard.remaining))
            if 'period_b' in arguments and 'period_a' not in arguments:
                return error_response(ErrorCode.INVALID_INPUT, 'period_b requires period_a.', field='period_a', quota=QuotaInfo(remaining=self.quota_guard.remaining))
            if tool_name == 'analyze_playlist' and bool(arguments.get('proposal_id')) == bool(arguments.get('playlist_id')):
                return error_response(ErrorCode.INVALID_INPUT, 'Supply exactly one playlist_id or proposal_id.', field='arguments', quota=QuotaInfo(remaining=self.quota_guard.remaining))
            for key in ('period_a', 'period_b'):
                if key in arguments:
                    period = arguments[key]
                    try:
                        dates = [datetime.fromisoformat(period[k].replace('Z', '+00:00')) for k in ('start','end') if k in period]
                        if len(dates)==2 and dates[0].replace(tzinfo=dates[0].tzinfo or timezone.utc) >= dates[1].replace(tzinfo=dates[1].tzinfo or timezone.utc):
                            raise ValueError()
                    except ValueError:
                        return error_response(ErrorCode.INVALID_INPUT, 'Invalid date range', field=key, quota=QuotaInfo(remaining=self.quota_guard.remaining))
            for field, parser in (("video", parse_video_ref), ("channel", lambda ref: parse_provider_channel_ref(self.provider, ref))):
                if field in arguments:
                    try:
                        parser(arguments[field])
                    except ValueError:
                        return error_response(ErrorCode.INVALID_INPUT, f"Invalid YouTube {field} reference.", field=field, quota=QuotaInfo(remaining=self.quota_guard.remaining))
            if tool_name == 'plan_playlist':
                for i, vid in enumerate(arguments.get('candidate_video_ids', [])):
                    if not VIDEO_ID_REGEX.fullmatch(vid) and not (isinstance(backend, RecordedProvider) and vid in backend._videos):
                        return error_response(ErrorCode.INVALID_INPUT, 'Invalid candidate video ID.', field=f'candidate_video_ids.{i}', quota=QuotaInfo(remaining=self.quota_guard.remaining))
            if tool_name == 'analyze_playlist' and 'playlist_id' in arguments:
                if not re.fullmatch(r'(?:WL|LL|(?:PL|UU|LL|RD|FL|OL|UL|PU|UUL|UUM|UUS|UUP|UUA)[A-Za-z0-9_-]{1,148})', arguments['playlist_id']):
                    return error_response(ErrorCode.INVALID_INPUT, 'Invalid playlist ID.', field='playlist_id', quota=QuotaInfo(remaining=self.quota_guard.remaining))
            if tool_name == 'plan_playlist':
                if not topic_tokens(arguments['topic']):
                    return error_response(ErrorCode.INVALID_INPUT, 'Topic needs at least one meaningful subject term.', field='topic', quota=QuotaInfo(remaining=self.quota_guard.remaining))
                if arguments.get('min_video_seconds', get_config().planner.min_video_seconds) > arguments['max_video_seconds']:
                    return error_response(ErrorCode.INVALID_INPUT, 'Minimum video length exceeds maximum.', field='min_video_seconds', quota=QuotaInfo(remaining=self.quota_guard.remaining))
            cfg = get_config()
            costs = self.quota_guard.costs
            l, q, w = costs['list'], costs['search'], costs['insert']
            attempts = cfg.retry.max_attempts if isinstance(backend, YouTubeProvider) else 1
            library_lists = 30 + (cfg.library.max_likes+49)//50 + cfg.library.max_playlists*(10+(cfg.library.max_playlist_items+49)//50)
            estimates = {'get_video_details': l, 'find_similar_videos': cfg.similarity.max_searches*q + (11 + (cfg.similarity.max_candidates+49)//50)*l,
                         'find_similar_channels': cfg.channels.max_searches*q+(12+3*cfg.channels.max_searches+11*cfg.channels.candidate_sampling)*l, 'recommend_videos': q+(library_lists+32)*l,
                         'analyze_engagement': library_lists*l, 'plan_playlist': 2*q+(cfg.planner.max_candidates+49)//50*l,
                         'analyze_playlist': 12*l if arguments.get('playlist_id') else 0, 'get_quota_status': 0}
            if tool_name == 'create_playlist':
                p = self.proposal_store.get_and_validate(arguments['proposal_id'], user_ns, arguments['confirmation_token'], allow_created=True)
                if p.status == 'partially_created' or p.playlist_creation_unknown:
                    return error_response(ErrorCode.PROPOSAL_INVALID, 'Previous write requires manual reconciliation.',
                        details=write_receipt(p), quota=QuotaInfo(remaining=self.quota_guard.remaining))
                if hasattr(self.proposal_store, "ensure_claim_available"):
                    self.proposal_store.ensure_claim_available(p.id, user_ns)
                estimates[tool_name] = 0 if p.status == 'created' else l*attempts + w*(1+len(p.videos))
            reserve_units = estimates[tool_name] if tool_name == 'create_playlist' else estimates[tool_name]*attempts
            self._reservation = self.quota_guard.reserve(user_ns, reserve_units)
            if isinstance(backend, YouTubeProvider):
                backend.require_tool_auth(tool_name)
            # Record each actual HTTP attempt, including failures and retries.
            if isinstance(backend, YouTubeProvider):
                backend.quota_hook = self._charge_http
            if tool_name == 'create_playlist' and p.status != 'created':
                if not p.videos or not all(x.get('met', True) for x in p.constraint_report.values() if isinstance(x, dict)):
                    raise ValueError('CONSTRAINTS_UNSATISFIABLE: revise the proposal before creation.')
                if not self.approval(p.model_copy(deep=True)):
                    raise ValueError('PROPOSAL_INVALID: Independent user approval required.')
                if hasattr(self.proposal_store, 'claim_write'):
                    claimed = self.proposal_store.claim_write(p.id,user_ns,arguments['confirmation_token'])
            response = handler(arguments, user_ns)
            return response.model_copy(update={'quota': QuotaInfo(spent=self._spent, remaining=self._projected_remaining(), cache_hits=self._hits)})
        except ValueError as ve:
            err_str = str(ve)
            code = ErrorCode.INVALID_INPUT
            for ec in ErrorCode:
                if ec.value in err_str:
                    code = ec
                    break
            return error_response(
                code=code,
                message=err_str,
                quota=QuotaInfo(spent=self._spent, remaining=self._projected_remaining()),
            )
        except RuntimeError as exc:
            err_str = str(exc)
            code = ErrorCode.INTERNAL_ERROR
            for ec in ErrorCode:
                if ec.value in err_str:
                    code = ec
                    break
            return error_response(
                code=code,
                message=err_str,
                quota=QuotaInfo(spent=self._spent, remaining=self._projected_remaining()),
            )
        except Exception as e:
            return error_response(
                code=ErrorCode.INTERNAL_ERROR,
                message=f"Internal error executing tool '{tool_name}'.",
                quota=QuotaInfo(spent=self._spent, remaining=self._projected_remaining()),
            )

        finally:
            if claimed:
                completed = self.proposal_store.get(arguments["proposal_id"], user_ns)
                safe_to_release = (
                    completed is not None
                    and not completed.playlist_creation_unknown
                    and completed.status in ("created", "pre_creation_failed")
                )
                if safe_to_release or not self._write_attempted:
                    self.proposal_store.release_write(arguments["proposal_id"])
            if isinstance(backend, YouTubeProvider):
                backend.quota_hook = None
            if self._reservation is not None:
                self.quota_guard.commit(self._reservation, self._spent, tool_name)
                self._reservation = None

    def _projected_remaining(self):
        if hasattr(self.quota_guard, "projected_remaining"):
            return self.quota_guard.projected_remaining(self._reservation, self._spent)
        return max(0, self.quota_guard.remaining + (self._reservation.units if self._reservation else 0) - self._spent)

    def _charge_http(self, action):
        units = self.quota_guard.costs[action]
        if self._reservation is None or self._spent + units > self._reservation.units:
            raise RuntimeError('BUDGET_INSUFFICIENT: Reserved workflow budget exhausted.')
        if hasattr(self.quota_guard, "charge_attempt"):
            self.quota_guard.charge_attempt(self._reservation, units, self._active_tool, action=action)
        self._spent += units
        if action == "insert":
            self._write_attempted = True

    def _build_quota_info(self, calls: list[CallRecord], tool_name: str, user_ns: str) -> QuotaInfo:
        actual_spent = sum(c.units for c in calls if not c.cache_hit)
        cache_hits = sum(1 for c in calls if c.cache_hit)
        if not isinstance(getattr(self.provider, 'provider', self.provider), YouTubeProvider):
            self._spent += actual_spent
        self._hits += cache_hits
        return QuotaInfo(
            spent=self._spent,
            remaining=self.quota_guard.remaining,
            cache_hits=cache_hits,
        )

    # 1. get_video_details (SPEC-L6-02)
    def _handle_get_video_details(self, args: dict[str, Any], user_ns: str) -> ToolResponse:
        vid_ref = args.get("video")
        if not vid_ref:
            raise ValueError("INVALID_INPUT: Parameter 'video' is required.")

        vid_id = parse_video_ref(vid_ref)
        res = self.provider.get_videos([vid_id])
        quota = self._build_quota_info(res.calls, "get_video_details", user_ns)
        if not res.value:
            return error_response(
                code=ErrorCode.NOT_FOUND_OR_PRIVATE,
                message=f"Video '{vid_id}' was not found or is private.",
                quota=QuotaInfo(remaining=self.quota_guard.remaining),
            )

        video = res.value[0]

        # Metadata digest (SPEC-L6-02, OPEN-13)
        top_tokens = tokenize(f"{video.title} {video.description}")[:8] if args.get("include_summary_terms", True) else []

        data = {
            "video_id": video.id,
            "title": str(video.title),
            "channel_id": video.channel_id,
            "channel_title": str(video.channel_title),
            "published_at": video.published_at.isoformat() if video.published_at else None,
            "duration_seconds": video.duration_seconds,
            "category_id": video.category_id,
            "language": video.language,
            "language_basis": video.language_basis,
            "tags": [str(t) for t in video.tags],
            "description": video.description.sanitize(300),
            "summary_basis": "metadata_only",
            "metadata_digest": {
                "key_terms": top_tokens,
            },
        }
        text = f"Retrieved metadata for video {video.id} ({video.duration_seconds or 0}s). Summary basis is metadata-only."
        return success_response(data=data, text=text, quota=quota)

    # 2. find_similar_videos (SPEC-L6-03)
    def _handle_find_similar_videos(self, args: dict[str, Any], user_ns: str) -> ToolResponse:
        vid_ref = args.get("video")
        if not vid_ref:
            raise ValueError("INVALID_INPUT: Parameter 'video' is required.")
        max_res = args.get("max_results", 10)
        if not (1 <= max_res <= 25):
            raise ValueError("INVALID_INPUT: 'max_results' must be between 1 and 25.")

        data, calls = find_similar_videos_service(self.provider, vid_ref, max_res)
        quota = self._build_quota_info(calls, "find_similar_videos", user_ns)
        text = f"Found {len(data.get('results', []))} similar videos for seed {data['seed']['id']}."
        return success_response(data=data, text=text, quota=quota)

    # 3. find_similar_channels (SPEC-L6-04)
    def _handle_find_similar_channels(self, args: dict[str, Any], user_ns: str) -> ToolResponse:
        ch_ref = args.get("channel")
        if not ch_ref:
            raise ValueError("INVALID_INPUT: Parameter 'channel' is required.")
        max_res = args.get("max_results", 10)
        if not (1 <= max_res <= 25):
            raise ValueError("INVALID_INPUT: 'max_results' must be between 1 and 25.")

        data, calls = find_similar_channels_service(self.provider, ch_ref, max_res)
        quota = self._build_quota_info(calls, "find_similar_channels", user_ns)
        text = f"Found {len(data.get('results', []))} similar channels for seed {data['seed']['id']}."
        return success_response(data=data, text=text, quota=quota)

    # 4. recommend_videos (SPEC-L6-05)
    def _handle_recommend_videos(self, args: dict[str, Any], user_ns: str) -> ToolResponse:
        max_res = args.get("max_results", 10)
        if not (1 <= max_res <= 25):
            raise ValueError("INVALID_INPUT: 'max_results' must be between 1 and 25.")

        data, calls = recommend_videos_service(self.provider, max_res)
        quota = self._build_quota_info(calls, "recommend_videos", user_ns)
        text = f"Generated {len(data.get('results', []))} recommendations from taste profile without watch history."
        return success_response(data=data, text=text, quota=quota)

    # 5. analyze_engagement (SPEC-L6-06)
    def _handle_analyze_engagement(self, args: dict[str, Any], user_ns: str) -> ToolResponse:
        scope = args.get("scope", "all")
        bucket = args.get("bucket", "month")
        p_a = args.get("period_a")
        p_b = args.get("period_b")

        data, calls = analyze_engagement_service(self.provider, scope, bucket, p_a, p_b)
        quota = self._build_quota_info(calls, "analyze_engagement", user_ns)
        text = f"Completed engagement analysis for scope '{scope}' over {data.get('total_items', 0)} items."
        return success_response(data=data, text=text, quota=quota)

    # 6. plan_playlist (SPEC-L6-07 Plan Phase)
    def _handle_plan_playlist(self, args: dict[str, Any], user_ns: str) -> ToolResponse:
        topic = args.get("topic")
        tot_dur = args.get("total_duration_seconds")
        max_dur = args.get("max_video_seconds")
        min_dur = args.get("min_video_seconds")
        lang = args.get("language")
        title = args.get("title")
        unknown_pol = args.get("unknown_language_policy")
        privacy = args.get("privacy")
        candidate_ids = args.get("candidate_video_ids")

        if not topic:
            raise ValueError("INVALID_INPUT: 'topic' is required.")
        if tot_dur is None or tot_dur < 60:
            raise ValueError("INVALID_INPUT: 'total_duration_seconds' must be >= 60.")
        if max_dur is None or max_dur < 30:
            raise ValueError("INVALID_INPUT: 'max_video_seconds' must be >= 30.")

        data, calls = plan_playlist_service(
            provider=self.provider,
            proposal_store=self.proposal_store,
            topic=topic,
            total_duration_seconds=tot_dur,
            max_video_seconds=max_dur,
            language=lang,
            title=title,
            unknown_language_policy=unknown_pol,
            privacy=privacy,
            candidate_video_ids=candidate_ids,
            user_ns=user_ns,
            min_video_seconds=min_dur,
        )
        quota = self._build_quota_info(calls, "plan_playlist", user_ns)
        text = f"Prepared proposal {data['proposal_id']} containing {len(data['videos'])} videos ({data['total_seconds']}s). User confirmation required before creation."
        return success_response(data=data, text=text, quota=quota)

    # 7. create_playlist (SPEC-L6-07 Write Phase)
    def _handle_create_playlist(self, args: dict[str, Any], user_ns: str) -> ToolResponse:
        proposal_id = args.get("proposal_id")
        token = args.get("confirmation_token")
        if not proposal_id:
            raise ValueError("INVALID_INPUT: 'proposal_id' is required.")
        if not token:
            raise ValueError("INVALID_INPUT: 'confirmation_token' is required.")

        data, calls = create_playlist_service(
            provider=self.provider,
            proposal_store=self.proposal_store,
            proposal_id=proposal_id,
            confirmation_token=token,
            user_ns=user_ns,
            write_scope_present=True,  # live scope verified at dispatch boundary
        )
        quota = self._build_quota_info(calls, "create_playlist", user_ns)
        text = data.get("message") or f"Playlist {data.get('status')} at {data.get('playlist_url')} with {len(data.get('created_items', []))} items."
        if data.get('status') == 'not_created':
            return error_response(ErrorCode(data['error_code']), data['message'], retryable=False, quota=quota)
        if data.get('status') == 'pre_creation_failed':
            raw_code = data.get('playlist_creation_error') or data.get('error_code') or 'INVALID_INPUT'
            try:
                code = ErrorCode(raw_code)
            except ValueError:
                code = ErrorCode.INVALID_INPUT
            return error_response(code, data['message'], retryable=True, quota=quota, details=data,
                next_step='Retry create_playlist with the same proposal_id and confirmation_token.')
        if data.get('status') == 'partially_created':
            code = ErrorCode(data.get('playlist_creation_error') or 'PARTIAL_FAILURE')
            return error_response(code, data['message'], retryable=False, quota=quota, details=data,
                next_step='Inspect the real account and reconcile before starting another write.')
        return success_response(data=data, text=text, quota=quota)

    # 8. analyze_playlist (SPEC-L6-08)
    def _handle_analyze_playlist(self, args: dict[str, Any], user_ns: str) -> ToolResponse:
        prop_id = args.get("proposal_id")
        pl_id = args.get("playlist_id")

        data, calls = analyze_playlist_service(
            provider=self.provider,
            proposal_store=self.proposal_store,
            proposal_id=prop_id,
            playlist_id=pl_id,
            user_ns=user_ns,
        )
        quota = self._build_quota_info(calls, "analyze_playlist", user_ns)
        text = f"Analyzed playlist containing {data['video_count']} videos from {data['channels_represented']} channels."
        return success_response(data=data, text=text, quota=quota)

    # 9. get_quota_status (SPEC-L6-09)
    def _handle_get_quota_status(self, args: dict[str, Any], user_ns: str) -> ToolResponse:
        st = self.quota_guard.status(user_ns)
        st["cache"] = {
            "hits_today": getattr(self.provider, "hits_today", 0),
            "hits_this_session": getattr(self.provider, "hits_today", 0),
            "scope": "current_server_process",
        }
        cfg = get_config()
        st["auth"] = {
            "state": getattr(getattr(self.provider, "provider", self.provider), "auth_state", "fixture"),
            "scopes": getattr(getattr(self.provider, "provider", self.provider), "scopes", []),
            "testing_mode_warning": cfg.auth.testing_mode,
            "testing_mode_note": "Google Testing-mode refresh tokens may expire after seven days; reauthorize locally if refresh fails." if cfg.auth.testing_mode else None,
        }
        backend = getattr(self.provider, "provider", self.provider)
        record = getattr(backend, "token_record", None)
        if record:
            st["auth"]["token_timing"] = record.public_timing()
        quota = QuotaInfo(
            spent=0,
            remaining=self.quota_guard.remaining,
            cache_hits=0,
        )
        if "accounting_basis" not in st:
            st["accounting_basis"] = "in_memory_fixture_or_local_estimates"
            st["quota_units_kind"] = "conservative_local_budget_credits"
            st["external_usage_included"] = False
            st["google_default_quota_reference"] = cfg.quota.google_reference.model_dump()
        text = f"Local weighted daily budget: {st['budget']}, spent today: {st['spent_today']}, remaining: {st['remaining']}. Not Google Cloud's quota dashboard."
        return success_response(data=st, text=text, quota=quota)
