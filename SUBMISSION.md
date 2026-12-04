# Final academic submission — Luminous Group

> **Latest acceptance evidence (4 December 2026, 22:53 IST):** [Final acceptance summary](docs/final_acceptance_2026-12-04.md) records the final Windows tests, recorded demonstration, successful live OAuth refresh and live read/planning checks. Live writes, native client skill walkthrough, final review and remote release remain unverified. Earlier counts and pending-read statements below are historical.

> **Later local evidence update (4 December 2026):** see [final group evidence](docs/final_group_evidence_2026-12-04.md) for the current candidate, 174/177 proposed mapped records, cache changes, prior remote evidence and remaining gates. Earlier counts and status statements below describe historical snapshots.

**Project:** YouTube Video Intelligence MCP Server
**Candidate:** v1.3.1, unreleased corrective changes, 4 December 2026

This archive contains the complete project checkout: source, tests, SRS, diagrams, ADRs, user and API documentation, traceability matrix, five Agent Skills, second brain, CI workflows and evaluation evidence. It is locally verified, not a claim of completed GitHub review, a published release or full live acceptance.

## Where to start

| Material | Location |
|---|---|
| Requirements | [Original SRS PDF](docs/Software_Requirements_Specification.pdf), [SRS reconciliation](docs/srs.md) |
| Architecture and design | [Architecture](docs/architecture.md), [diagrams](docs/diagrams/README.md), [ADRs](docs/adr/README.md), [data models](docs/data_models.md) |
| Development process | [Plan](docs/development_plan.md), [traceability](docs/traceability.md), [CSV matrix](docs/traceability.csv), [defect log](docs/defect_log.md) |
| How to run | [Execution guide](EXECUTION_GUIDE.md), [user guide](docs/user_guide.md), [tool schemas](docs/api.md) |
| Testing | [Current submission audit](docs/submission_audit_2026-12-04.md), [historical evaluation summary](docs/evaluation_summary.md), `evaluation/submission_2026-12-04/` |
| Knowledge and skills | [Brain index](brain/index.md), `skills/`, [agent rules](AGENTS.md) |
| GitHub | [Handoff](docs/github_handoff.md), `.github/workflows/` (historical remote evidence; current access unverified) |

## Reproduce the offline verification

Open the extracted project root in a terminal. Use Python 3.12 or later.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt ruff
$env:PYTHONPATH = (Resolve-Path src).Path
$env:YT_PROVIDER = "recorded"
Remove-Item Env:YT_FIXTURES_DIR -ErrorAction SilentlyContinue
Remove-Item Env:YT_CONFIG_PATH -ErrorAction SilentlyContinue
$py = ".\.venv\Scripts\python.exe"
& $py -m pytest -q
& $py scripts/local_check.py
& $py scripts/secret_scanner.py
& $py scripts/validate_skills.py
& $py scripts/validate_brain.py
& $py scripts/phase7_docs_check.py
& $py scripts/phase5_verify.py
& $py scripts/phase5_refine_scratch.py
& $py scripts/demo.py
.\.venv\Scripts\ruff.exe check --select E9,F63,F7,F82 src/yt_mcp scripts tests
```

On Linux/macOS: create `.venv`, run `.venv/bin/python -m pip install -r requirements.txt ruff`, export `PYTHONPATH=src` and `YT_PROVIDER=recorded`, unset `YT_FIXTURES_DIR` and `YT_CONFIG_PATH`, then run the corresponding commands with `.venv/bin/python` and `.venv/bin/ruff`. No Google credentials are needed for recorded-mode testing. The recorded provider simulates playlist writes only.

## Final team actions

1. Independently review the corrective changes and execute the commands above. Preserve the existing private Git history: do not create a replacement repository or overwrite the remote with the ZIP. Merge only via the actual reviewed PR and successful CI.
2. Verify current PR #51 status, historical review records, current main HEAD and final release tag. Map remaining requirement issue/PR links using genuine remote records; no guessed links. If a release is accepted by the team, tag the verified main commit under its actual release version.
3. Demonstrate FR-1–FR-5 in the actual MCP client, `video-to-playlist` with genuine explicit approval, `local-check`, and `brain-query`. Keep the live API check separate; configure its key using GitHub repository secrets, never a committed file. Do not submit OAuth token files, private state or live private-account output.
4. Disclose the remaining evaluation limits and open requirements from the audit. Do not claim the ranking target passed. The revised schedule and other new changes have not run on remote GitHub Actions.

If the deadline requires uploading a ZIP, this is the corrected locally verified candidate; it is not a substitute for the Stage 4 live review or final GitHub release evidence.

## Latest client acceptance update — 4 December 2026

All five functional requirement areas have been demonstrated live.

The video-to-playlist workflow completed actual playlist creation,
independent desktop approval and closing analytics. The private
playlist was independently verified in YouTube.

The brain-query client demonstration and local-check report
interpretation also completed successfully.

See [Final Agent Skills Demonstration](docs/final_agent_skills_demo.md).

Earlier pending-demonstration statements describe historical snapshots.
Remaining review, ranking, traceability, deployment and release
limitations are explicitly retained.
