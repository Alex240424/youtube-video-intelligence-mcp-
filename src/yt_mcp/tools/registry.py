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
            approval=self.approval,
        )
        quota = self._build_quota_info(calls, "create_playlist", user_ns)
        text = data.get("message") or f"Playlist {data.get('status')} at {data.get('playlist_url')} with {len(data.get('created_items', []))} items."
        if data.get('status') == 'not_created':
            return error_response(ErrorCode(data['error_code']), data['message'], retryable=False, quota=quota)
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
