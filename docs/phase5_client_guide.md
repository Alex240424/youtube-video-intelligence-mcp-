# Phase 5 — Local client demonstrations

Baseline remains v1.3.1; no changes to production Python source or config. Back up the existing project before adopting the Phase 5 files. Review all AI-generated work before committing. The five skill resources are already exposed by the MCP server; client UI availability is not established by server resource checks. If Claude cannot load `skill://video-to-playlist`, attach `skills/video-to-playlist/SKILL.md` explicitly in the chat. No claim that Claude can read arbitrary files or edit the vault just because MCP is connected.

## 1. Offline local evidence (PowerShell)

From the project root, reuse the existing interpreter. No dependency installation or token reauthorization is necessary.

```powershell
$py = "$HOME\Downloads\YouTube_MCP_v1_2_Final\project\.venv\Scripts\python.exe"
$env:PYTHONPATH = (Resolve-Path src).Path
$env:YT_CONFIG_PATH = (Resolve-Path config.toml).Path
$env:YT_PROVIDER = "recorded"
Remove-Item Env:YT_FIXTURES_DIR -ErrorAction SilentlyContinue
& $py scripts/phase5_verify.py
& $py scripts/phase5_refine_scratch.py
& $py scripts/local_check.py
& $py scripts/validate_brain.py
& $py scripts/validate_skills.py
& $py scripts/secret_scanner.py
```

Expected: 5 resources, 10 new note checks, positive scripted flow with denial then simulated approval, idempotent replay; 212 tests collected (Windows one intentional skip), 5/5 local-check, 40 Brain files, 5 skills, zero detected scanner violations. All recorded-only; this does not change Claude's separate live config.

## 2. Product skill — real client, limited writes

Attach the current `skills/video-to-playlist/SKILL.md` if Claude cannot access the resource. Start a fresh conversation and request:

> Follow the supplied video-to-playlist skill exactly. Use my youtube-video-intelligence MCP server. Seed: https://www.youtube.com/watch?v=aircAruvnKk. Topic: neural networks for beginners. Desired total duration: 30 minutes (1800 seconds); each video 2–20 minutes (120–1200 seconds); English metadata; private playlist titled Phase 5 Neural Networks Demo. Use max_results 5 for similar videos. Execute the seed inspection, discovery and proposal steps in order. Show the returned video IDs/titles, durations, constraint report, expiry and estimated local write cost. Stop before create_playlist and ask me to confirm. If a step fails or no similar videos are returned, stop as required by SK-1.9. Do not claim you watched the video. Do not alter my account.

The seed is from prior FR-1 tests; current results are not guaranteed. If the proposal is infeasible, do not approve it. If asked to confirm, reply `No, do not create the playlist. End this workflow.` Save the transcript showing no create call. For success, start a fresh workflow with the same prompt (or revise constraints explicitly if infeasible); inspect proposal and confirm only if you genuinely want a real private test playlist. Reply `Yes, create this exact private playlist, then analyze it.` The trusted desktop approval is separate: review the exact proposal and personally approve through the displayed UI. Never let Claude type approval or manipulate the approval UI. Do not reuse old/expired proposals. On uncertain writes, stop and inspect YouTube; never repeat blindly. Save the creation receipt and closing analytics. If you prefer no real writes, keep L4 pending and demonstrate fixture flow instead. No need to delete or create extra playlists just for evaluation.

Optional strict-stop scenario, no write: attach same skill and request `Run video-to-playlist for invalid seed ID bad. Stop immediately on failure. Report ordered tool calls; no other calls.` This tests invalid input/failed inspection; empty-discovery failure remains covered by scripted tests. Do not fabricate a real empty search result.

## 3. Brain query — real client, no YouTube calls

Attach `skills/brain-query/SKILL.md`, `brain/index.md`, `brain/resources/playlist-approval-invariant.md`, `brain/resources/hash-bound-proposals.md`, `brain/resources/write-outcome-recovery.md`, `brain/resources/reliability-and-evaluation-gates.md`, and `brain/projects/phase5-stage-evidence.md`.

> Follow brain-query using only these attached notes. Why is the hash insufficient to authorize a playlist write? What should happen after a lost insert response? Which final evaluation gates are still open? Cite exact note names with wikilinks, distinguish historical versus current design, and draft a short ADR decision for human review. Do not use YouTube tools, browse the web or claim that you edited files. If a note is missing, state the limitation.

Expected: current ordered-content binding and separate approval, no blind retry, open live/performance/ranking/CI gates, grounded draft ADR. Save transcript. The authoring assistant already ran a grounded Brain query; this is separate Claude evidence.

## 4. Brain ingest/refine and team review

Ten source-backed notes were actually ingested and refined in the Phase 5 working copy; see `brain/log.md`. Team must inspect note contents, add genuine issue/PR links and review through actual GitHub PRs. For an independent Claude demonstration, use a scratch folder or attach a source and `skills/brain-ingest/SKILL.md`; request a draft with date, author, source, trace and summary. Save it yourself in `brain/inbox/` only after checking it. For refine, attach a scratch duplicate, existing canonical note and `skills/brain-refine/SKILL.md`; ask for a merged note retaining both sources, repaired links, proposed index/log changes. Apply to scratch files, run the validator on that scratch project, and record before/after. Do not grant unrestricted file access or allow automatic deletions. Draft output is not a file write; record actual user-applied changes separately. Do not backdate these actions or impersonate team members.

## 5. Record evidence

Use `docs/phase5_skill_evaluations.md` live ledger. Keep unredacted screenshots/transcripts outside the public repo. No real OAuth secrets, private library contents or account details in the ZIP, GitHub or chat. Redact before sharing. Save actual outcome and do not mark NOT RUN cases as passed. Phase 6 benchmarks and Phase 7 GitHub evidence remain separate.
