# YouTube Video Intelligence MCP — v1.3.1

> **Current status (2 December 2026):** The supplied repository status records all 19 task PRs merged, including PR #49, with one historical approval exception (PR #14). PR #50 was independently approved at `a29473c391936ea2696eb4b8cd8a1c49b6f93c72` and merged at `da626f3cd550062f28bbe0d97d83b28b71170a76`; the supplied post-merge main CI run `46897009665` succeeded. Earlier candidate/pending-merge statements below are retained as historical snapshots, not current instructions. PR #51 includes the numeric-ID implementation at `dcdbdd4` and documentation reconciliation at `9f18d2d`. Offline PR CI passed on both commits. The reviewer confirmed the implementation, tests and reconciled verification counts. This status-only follow-up addresses the remaining wording clarification. Final independent approval and merge remain pending. No merge or release is claimed. Formal release gates remain open; see [final audit report](docs/final_audit_2026-12-02.md).

## 1. Windows installation and offline verification

Keep the old project as a backup. Quit Claude Desktop and stop any manual MCP process. Extract this archive into a **new** folder. Open the extracted folder containing `src/`, `scripts/` and `requirements.txt` in VS Code. Python 3.12 recommended. No virtual environment, Git history, credential file or private state database is bundled.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:PYTHONPATH="src"
$env:YT_PROVIDER="recorded"
Remove-Item Env:YT_FIXTURES_DIR -ErrorAction SilentlyContinue
python -m pytest -q
python -m pytest -q
python scripts/local_check.py
python scripts/demo.py
python scripts/validate_brain.py
python scripts/validate_skills.py
python scripts/secret_scanner.py
```

Historical 2 December verification (see [4 December submission audit](docs/submission_audit_2026-12-04.md) for current counts): PR #51 adds nine regression test methods, including the numeric JSON-RPC ID follow-up. On the updated runtime at `dcdbdd4`, Windows verification reported **274 pytest tests passed, one expected POSIX-only permission test skipped, and 101 subtests passed**; local-check ran 232 unittest tests (one skipped). Linux audit verification reported 275 passed, 101 subtests passed and 232 local-check tests. The focused regression suite passed all nine methods (33 subtests). See [the final audit report](docs/final_audit_2026-12-02.md) for the baseline, initial audit and latest results separately. The historical run had all five local-check steps pass, 54 Brain notes with zero broken links, five skills and zero scanner violations. Current counts are in the submission audit; local-check now runs the full pytest suite. These offline checks are not proof of live results. On Linux/macOS use `source .venv/bin/activate`, `export PYTHONPATH=src`, `export YT_PROVIDER=recorded`.

Canonical runtime: `src/yt_mcp`. Legacy `src/youtube_mcp` and legacy tests are retained for reference/migration, not as the entry point. The original four PDFs and the separately supplied revised 17-page SRS are preserved; the 1.1, 1.2, 1.2.1 and 1.3 release notes describe implementation refinements to their historical design.

### Recorded recommendation demo (optional)
The default small fixture deliberately produces `NOT_ENOUGH_DATA` at the normal minimum of 10 distinct preference items. Use the richer entirely synthetic dataset to demonstrate successful recommendations without lowering the production threshold:

```powershell
$env:YT_FIXTURES_DIR=(Resolve-Path tests/fixtures/rich).Path
python -m yt_mcp.server
```

For the cold-start test remove `YT_FIXTURES_DIR` and restart. The demo script uses the small dataset with a reduced demo-only threshold. No fixture mode consumes real quota.

## 2. Existing Google Cloud and OAuth setup

Reuse the Google project, restricted YouTube API key and Desktop OAuth client JSON you already created. Do not create extra projects for quota. Do not copy your private JSON or tokens into the project.

On Windows, the live provider can read `YT_API_KEY` from the process environment or existing Windows user environment. If required, set the key privately in the terminal or Windows user environment; never paste it into source code or Claude's JSON configuration. The Windows registry/user environment and local token JSON are not encrypted secret stores; use this project only under your trusted local OS account.

**Upgrading from v1.1/v1.2:** keep the existing token and databases. Do not reauthorize before the refresh test. Run `python -m yt_mcp.auth.cli --status` to view safe expiry timestamps. After the stored expiry passes, invoke an authenticated library read (for example `analyze_engagement` with subscriptions scope), then check status again. A new issue/expiry timestamp and successful read establish refresh evidence. For a new installation or rejected refresh only, close Claude and authorize read-only:

```powershell
$env:PYTHONPATH="src"
python -m yt_mcp.auth.cli --client-secrets "$HOME\YouTubeMCP_Private\client.json"
$env:YT_PROVIDER="live"
python -m yt_mcp.server
```

If you have already set the API key, do not reveal it. The CLI records the external client JSON path and a local authorization namespace; the provider attempts automatic refresh on expiry, but reports `AUTH_EXPIRED` if the refresh token is missing, revoked, expired in Testing mode or rejected by Google. Reauthorize and restart in that case. `get_quota_status` itself does not contact Google or refresh tokens.

## 3. Claude Desktop integration

Quit Claude completely. Open Settings > Desktop app > Extensions > Local MCP servers > Edit config. Update only the `youtube-video-intelligence` server entry; retain unrelated app preferences. Use the **actual path to the new extracted project**, with escaped backslashes in JSON. Example:

```json
{
  "mcpServers": {
    "youtube-video-intelligence": {
      "command": "C:\\path\\to\\project\\.venv\\Scripts\\python.exe",
      "args": ["-m", "yt_mcp.server"],
      "env": {
        "PYTHONPATH": "C:\\path\\to\\project\\src",
        "YT_CONFIG_PATH": "C:\\path\\to\\project\\config.toml",
        "YT_PROVIDER": "recorded"
      }
    }
  }
}
```

The example directory is illustrative: use the folder you actually extracted. Save, completely restart Claude, verify Running, then ask it to invoke `get_video_details` for `synth_vid01`. For the rich synthetic demonstration optionally set `YT_FIXTURES_DIR` to the absolute `tests/fixtures/rich` path in the server environment. To switch to live, remove the fixture override and change `YT_PROVIDER` to `live`; fully restart Claude. Test public metadata first (`aircAruvnKk`), then read-only recommendations and engagement. Do not repeatedly consume quota merely to repeat unchanged tests.

## 4. Live creation from Claude: opt-in native approval

This feature is implemented and its failure/timeout boundaries are tested offline. Phase 5 user-reported live Claude workflow and private-playlist screenshot demonstrate creation; the approval dialog was user-attested, not photographed.

1. Quit Claude completely. In the updated project terminal, run `python -m yt_mcp.auth.cli --client-secrets "$HOME\YouTubeMCP_Private\client.json" --write` only when ready to test real playlist creation. Review the scope.
2. In the Claude server's `env` section add `"YT_APPROVAL_UI": "desktop"` alongside `"YT_PROVIDER": "live"`. Restart Claude. Use `get_quota_status` to check the write scope. On the same machine, run `python -m tkinter` if you need to check whether the native Tk interface is installed; close its test window afterwards.
3. Ask Claude to plan a **private** playlist and stop for review. Example: a 30-minute English playlist on neural networks, maximum 15 minutes, minimum 2 minutes. Check actual proposal and constraint report.
4. If satisfied, explicitly ask Claude to create that exact proposal. It must pass the proposal ID and hash to the write tool. A native local dialog should independently show the proposal. Review it and personally type the exact `APPROVE <proposal_id>` phrase, then click Approve actual write. Do not give the AI computer-use, shell or approval-window control. Close or Cancel to decline. The dialog denies on timeout (up to 90 seconds or proposal expiry), missing GUI, incorrect/absent confirmation or close.
5. Inspect the returned result and playlist URL; use `analyze_playlist` to verify. If the request times out, has an ambiguous result, or reports partial creation, inspect your actual YouTube account before trying another proposal. Do not blindly replay a write. A completed receipt can be returned without another write for the same stored proposal in the same authorization namespace.

For manual terminal use, omit `YT_APPROVAL_UI` or set it to `terminal`; the server uses the trusted controlling terminal, never JSON-RPC stdin. If the GUI is unavailable, cancel the client workflow and use terminal mode. After a write demonstration, close Claude, reauthorize read-only and restart to restore minimum access. Explicit reauthorization starts a new proposal namespace and requires fresh planning.

## 5. Verification prompts

- FR-1: Find five videos similar to `aircAruvnKk`, with scores and complete reasons. Examine whether topic matches improved; fewer relevant results are preferable to fabricated matches.
- FR-2: Find channels similar to `UCYO_jab_esuFRV4b17AJtAw`, with reasons, seed profile, discovery queries and candidate rejection diagnostics. Compare against v1.2 and v1.2.1 (zero qualified channels).
- FR-3: Recommend five videos from my library, with basis, coverage, complete score reasons and no watch history.
- FR-4: Compare two date ranges and display both summaries, full distribution differences, category share deltas and durations.
- FR-5: Plan an English playlist, specify an appropriate minimum length, and report constraints; do not create before approval.
- Quota: Check usage, restart the live server, and check again. The local daily HTTP attempt ledger should persist. Do not assume this equals Google's dashboard.

## 6. Local state and limits

- Local state lives outside the project under `$HOME\.config\yt_mcp` on Windows (same home-relative layout on other systems): token JSON, quota SQLite database, and credential-session-specific proposal SQLite databases. Do not upload these files. Cache is still in-memory. Existing v1.1 quota rows are preserved during migration; old rows without action classifications are explicitly marked unclassified. Earlier v1.0 usage and external API usage are not imported. The weighted local ledger is conservative, not Google billing. Abandoned reservations are held conservatively until the Pacific-day reset.
- Data collection follows bounded, configurable paging: default up to 100 likes, 100 subscriptions, 10 playlists, 100 entries per playlist, at most 10 pages per paged provider operation. Coverage/truncation fields state when more results exist. This is library analysis, not watch history or all historical activity.
- Minimum video duration defaults to 60 seconds (new configurable policy). The optional `min_video_seconds` argument overrides it explicitly. Language uses primary language metadata and conservative conflict detection, not audio transcription. Exact-second selection optimizes time-weighted relevance and target proximity; no claim of guaranteed educational usefulness or perfect semantic rankings.
- This is a single-user local application, not a multi-tenant service. Persistent receipts are scoped to one authorization session; explicit reauthorization creates a different namespace. Ambiguous writes remain claimed and are not blindly retried; reconcile manually before new plans. Local storage is not a substitute for a production secret manager or malicious-host defenses.
- Earlier source documents, legacy tests and design notes are retained; some historical documentation refers to legacy APIs and counts. See `docs/v1_3_release_report.md`, `docs/v1_2_1_release_report.md`, `docs/v1_2_release_report.md` and `docs/v1_1_repair_report.md` for the current canonical changes and evidence. No claim of full SRS acceptance, empirical live ranking accuracy, full legacy migration, actual Windows GUI interoperability or GitHub CI/review evidence is made. Those must be verified on your machine/repository.

## 7. v1.3 terminal-only FR-2 acceptance (no Claude messages required)

Open the new extracted `project` folder in VS Code. Reuse your existing v1.2 Python environment without copying it. In PowerShell:

```powershell
$py = "$HOME\Downloads\YouTube_MCP_v1_2_Final\project\.venv\Scripts\python.exe"
$env:PYTHONPATH = (Resolve-Path src).Path
$env:YT_CONFIG_PATH = (Resolve-Path config.toml).Path
$env:YT_PROVIDER = "recorded"
Remove-Item Env:YT_FIXTURES_DIR -ErrorAction SilentlyContinue
& $py -c "import yt_mcp; print(yt_mcp.__version__)"
& $py -m pytest -q
& $py scripts/local_check.py
```

Expected version `1.3.1`, 212 tests (one POSIX-only skip on Windows) and 5/5 checks. The compact acceptance script defaults to recorded mode; `--live` explicitly selects the real provider. It sends exactly one read-only FR-2 MCP request. Run once with a fresh report filename outside the repository:

```powershell
& $py scripts/fr2_acceptance.py --live --channel UCYO_jab_esuFRV4b17AJtAw --max-results 5 --output "$HOME\Downloads\fr2_v13_report.json"
```

Review discovery queries, classified subjects, returned channels and independently sampled matching upload examples. If zero channels qualify, do not retry unchanged: share the compact console output and the full public-metadata report. A nonzero result is not automatically a relevance pass. No real API calls were made during the release build; a live acceptance pass is still required. Use additional seed channels from distinct domains during final evaluation, not repeated calls for the same seed. No new dependencies. The existing credentials, quota and proposal databases remain compatible; the Phase 4 retention policy removes expired unused plans and aged resolved receipts/ledger rows, and new write receipts distinguish ambiguous outcomes. Quota reservation remains 1,932 weighted local credits at default retry settings, unused reservation is released. Do not create another real playlist merely to test this read-only patch. See the v1.3 report for the classifier limitations and test methodology.

## 8. Phase 4 verification and retention (v1.3.1)

Reuse the prior virtual environment if it still exists. From the newly extracted project directory on Windows:

```powershell
$py = "$HOME\Downloads\YouTube_MCP_v1_2_Final\project\.venv\Scripts\python.exe"
$env:PYTHONPATH = (Resolve-Path src).Path
$env:YT_CONFIG_PATH = (Resolve-Path config.toml).Path
$env:YT_PROVIDER = "recorded"
Remove-Item Env:YT_FIXTURES_DIR -ErrorAction SilentlyContinue
& $py -c "import yt_mcp; print(yt_mcp.__version__)"
& $py -m pytest -q
& $py scripts/local_check.py
& $py scripts/demo.py
& $py scripts/validate_brain.py
& $py scripts/validate_skills.py
& $py scripts/secret_scanner.py
```

Read-only credential ACL screening (does not change permissions or read the credential contents):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_windows_permissions.ps1 -ClientSecretsPath "$HOME\YouTubeMCP_Private\client.json"
```

A REVIEW REQUIRED result is not automatically a compromise: inspect the ACL locally; do not share raw credential files, identity names or private state. The screen does not prove effective access. On POSIX default state directory mode is 0700 and the token file is 0600.

Retention: expired unused/unclaimed plans are removed on local store activity; completed receipts are retained until 30 days after proposal expiry, after which the old proposal ID is invalid and cannot be replayed. Daily quota history and old reservations older than 30 Pacific calendar days are pruned on ledger activity; current-day records are preserved. Unresolved writes and active claims remain until human reconciliation. After inspecting YouTube, shutting down every MCP server, and allowing expiry plus 24 hours to pass, an operator may explicitly forget an old reconciled unresolved local receipt using `python scripts/forget_reconciled_proposal.py PROPOSAL_UUID`. This is optional local maintenance, not an MCP tool; do not run it just to test. Live playlist entries and OAuth-only metadata are not cached across requests; other expired in-memory entries are swept on activity. SQLite secure-delete is used for deletions, but this is not forensic erasure of backups or filesystem copies.

Incomplete writes return a structured non-retryable error. `error.details` distinguishes `created_items`, `failed_items`, `unknown_items`, `not_attempted_items`, `playlist_creation_unknown`, and the known playlist ID/URL. Read a stored receipt using `analyze_playlist` with its proposal ID. Older incomplete receipts are treated conservatively as uncertain. No automatic POST retry. Do not run real fault injection or repeat completed live playlist creation for testing.

The new 43 tests use synthetic data and mocked transports. Actual Claude skill evaluations, Windows permission screening and later-phase performance, ranking, concurrency, CI and team-process evidence remain pending. See `docs/v1_3_1_phase4_report.md` and `docs/api.md`.

## Phase 5 skill evidence supplement
See `docs/phase5_client_guide.md` for exact local and Claude prompts; `docs/phase5_skill_evaluations.md` records actual scripted and AI-assisted vault evidence and remaining live cases. Run `python scripts/phase5_verify.py` (always recorded mode). Runtime remains v1.3.1; no new credentials or environment required.

## Phase 6 evaluation supplement
See `docs/phase6_execution.md` for recorded and explicit opt-in live benchmarks, ranking metrics, mock concurrency, and local verification. See `docs/phase6_evaluation_report.md` for actual measurements and unresolved requirements. Runtime remains v1.3.1.

## Phase 7 / Task 4d integration handoff

This guide's installation and release-specific instructions above describe the historical v1.3.1 project. For the current Task 4d integration candidate, use the existing repository checkout rather than importing or replacing its Git history.

- Repository: `Alex240424/youtube-video-intelligence-mcp-` (private).
- Default branch: `main`.
- Task branch: `docs/final-integration`.
- Tracking issue: #48.
- Verified base commit: `e80a6aa064db79ae3ba9c87e94ef3888c430ecd8`.

Task 4d includes a canonical `analyze_playlist` tool-schema change in `src/yt_mcp/tools/definitions.py`, in addition to documentation and evidence reconciliation. Do not describe the source tree as byte-for-byte unchanged.

Current local verification results are recorded in `docs/phase7_verification.txt`. They include 261 passed tests, 1 skipped test and 68 passed subtests from `python -m pytest -q`; separate local-check, recorded-provider, Brain, skills, secret-scanner, Ruff and documentation-check results are also recorded there.

The documentation checker passed locally, but independent Task 4d review, Task 4d PR checks, outstanding team acceptance decisions, final demonstration and release approval remain pending. See `docs/phase7_status.md` and `docs/github_handoff.md`.

Keep private course specifications, credentials, tokens, personal information and raw restricted evaluation artifacts out of unauthorized distributions. No live API request is required for the documented local verification commands.

## Task 4d Current Status — 2 December 2026

Task 4d has been submitted as PR #49 and its GitHub check succeeded. The CI workflow runs `python -m pytest -q` and retains the Phase 7 documentation check.

Four `analyze_playlist` invalid-argument regression tests were added. The focused command `python -m pytest tests/test_phase4_compliance.py -q` reported 46 passed, 1 skipped and 6 subtests passed in 4.24 seconds.

The previously recorded 1 December full-suite result remains historical. Run `python -m pytest -q` again to obtain a current full-suite result; do not present the focused test result as a replacement.

Independent PR #49 review and acceptance, outstanding team acceptance decisions, formal ADR ratification, broader live validation, the final MCP client demonstration and release approval remain pending. No production readiness or release approval is claimed.
