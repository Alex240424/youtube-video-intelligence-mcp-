# Phase 6 local execution guide (Windows PowerShell)

Run from the official team repository root `YouTube_MCP_Team` on the intended evaluation commit, with its existing virtual environment. Claude configuration remains unchanged. Close Claude during measurements to avoid unrelated quota/cache activity. Use a new filename each time; scripts refuse overwrite.

```powershell
$py = (Resolve-Path ".venv\Scripts\python.exe").Path
$out = Join-Path $HOME ("Downloads\Task4b_Evaluation_" + (Get-Date -Format "yyyyMMdd_HHmmss"))
New-Item -ItemType Directory -Path $out | Out-Null
$env:PYTHONPATH = (Resolve-Path src).Path
$env:YT_CONFIG_PATH = (Resolve-Path config.toml).Path
$env:YT_PROVIDER = "recorded"
Remove-Item Env:YT_FIXTURES_DIR -ErrorAction SilentlyContinue
& $py scripts/phase6_benchmark.py --trials 30 --output "$out\phase6_windows_recorded.json"
& $py scripts/phase6_concurrency.py --output "$out\phase6_windows_concurrency.json"
& $py scripts/phase6_ranking.py --output "$out\phase6_windows_ranking.json"
& $py scripts/local_check.py
& $py scripts/validate_brain.py
& $py scripts/validate_skills.py
& $py scripts/secret_scanner.py
```

Expected: 420 recorded tool calls (30 cold/warm pairs per tool), all tool envelopes successful on default fixture; timings vary. Concurrency and metric tests should pass. Current full pytest baseline after Stage 3 corrections: 261 passed, 1 skipped and 68 subtests passed on Windows. `local_check.py` runs a different unittest subset. Run `& $py -m pytest tests -q` for full verification. Ranking coverage is intentionally not a pass threshold. If a target fails, preserve actual result, do not edit data. CSV accompanies performance JSON.

## Opt-in live benchmark (after offline results)

Only run with consent to spend local quota. No new playlist writes; `plan_playlist` creates local expiring proposal state only. Existing OAuth may refresh locally. Default one cold/warm pair for each of six tools, or seven with `--playlist-id` supplied for an already-created playlist. Cap 4000 local credits by default; before each call, skip if worst-case reservation + consumed credits exceeds cap or remaining day budget. This conservative cap is not a guarantee about Google actual quota. The production persistent guard remains active. Stop on first live tool error; no outer retries. Restart the script only with a new output path and after diagnosing errors; interruption can leave a conservative reservation until reset. Each fresh server instance starts a new cache; warm means immediately repeated within that instance. Output excludes raw responses, private IDs and library contents; aggregate result counts can still reveal approximate account activity. Keep reports local.

```powershell
& $py scripts/phase6_benchmark.py --live --max-live-credits 4000 --output "$out\phase6_windows_live.json"
```

For existing playlist analytics add `--playlist-id` followed by your already-created playlist ID; do not create another playlist. To test one workflow only, add `--tool find_similar_channels` (repeat `--tool` to select multiple). With one observation per cache state, the reported median/p95 both equal that sample; interpret as pilot timings, not stable tail latency. Use `--trials 2` only after quota review. Team must agree targets before claiming NFR-PERF compliance. Live script never invokes `create_playlist` and saves no raw account data. Return JSON/CSV outputs, not secrets or screenshots of credentials.

## Review

Review `evaluation/performance_targets.json` with your team. Independently review binary labels in the two ranking-label JSON files; retain original labels and record disagreement, do not silently change to improve metrics. Discuss local single-user deployment scope with course staff; the mock concurrency check does not prove actual multi-user OAuth support. Keep all genuine evidence, not fabricated PRs or reviews.

For Task 4b, preserve historical Linux evidence and keep superseded Windows reports in a local archive before updating the assigned Windows evidence files. Record the measured source commit, actual results and label-review limitations in the evaluation summary. Do not rerun live workloads merely to fill missing evidence.
