# GitHub handoff — review candidate, not a published release

> **Current status (2 December 2026):** The supplied repository status records all 19 task PRs merged, including PR #49, with one historical approval exception (PR #14). PR #50 was independently approved at `a29473c391936ea2696eb4b8cd8a1c49b6f93c72` and merged at `da626f3cd550062f28bbe0d97d83b28b71170a76`; the supplied post-merge main CI run `46897009665` succeeded. Earlier candidate/pending-merge statements below are retained as historical snapshots, not current instructions. PR #51 includes the numeric-ID implementation at `dcdbdd4` and documentation reconciliation at `9f18d2d`. Offline PR CI passed on both commits. The reviewer confirmed the implementation, tests and reconciled verification counts. This status-only follow-up addresses the remaining wording clarification. Final independent approval and merge remain pending. No merge or release is claimed. Formal release gates remain open; see [final audit report](final_audit_2026-12-02.md).

## 1. Repository identity and safety

Verified repository: `Alex240424/youtube-video-intelligence-mcp-` (`https://github.com/Alex240424/youtube-video-intelligence-mcp-`), private, with `main` as the default branch. Task 4d is submitted as PR #49 from `docs/final-integration`, linked to issue #48. The verified Task 4d base was `e80a6aa064db79ae3ba9c87e94ef3888c430ecd8`, which includes merged PR #47. The earlier preparation-stage wording described the status as of 1 December 2026. Independent verification is complete for commit `259131e255dde7d3b903b7d992e3f2a9a11c312a`; formal PR acceptance and merge remain pending. Do not describe this repository as a newly created import or claim that its earlier Git history was reconstructed. Use a team-owned private repository if course materials or member details are not approved for public release. Do not upload this entire ZIP blindly: the original PDFs include course/team information, historical docs and ADRs may contain names or paths, and raw live timing/count reports may reveal aggregate account activity. Keep those artifacts in the private submission copy unless specifically approved. The ignore file is defense in depth, not a removal mechanism for tracked files. Inspect the existing Git history for previously tracked secrets or private materials; rotate exposed secrets and coordinate history remediation with repository owners if necessary. Never share credentials with an AI assistant or commit token/SQLite state.

## 2. Branching and review policy (proposed; team must adopt)

- Protect the actual default branch (`main` or the repository's existing equivalent). Require a reviewed PR and successful offline CI; no force-push or direct unreviewed merge. Configure rules in GitHub with maintainer permission.
- Create a real issue for each workstream or defect, with requirement IDs, evidence, expected behavior, owner and acceptance checks. Assign owners based on actual work, not generated historical attribution.
- For Task 4d, continue on the existing `docs/final-integration` branch; do not create another branch. For future tasks, use short-lived branches such as `test/evaluation-review`, `chore/ci-gates` or `fix/<issue>-<slug>`, created from the latest reviewed default branch. Commit coherent actual changes with meaningful messages; each member authors their own work and reviews others. Every AI-generated line requires human review. Use issue/PR URLs in traceability and Brain notes, not placeholders as proof of compliance.
- Do not manufacture historical contributions, backdate commits or impersonate members. If prior stage evidence is missing, state that limitation and record current work honestly.

## 3. Inspect existing repository first (read-only)

Use the existing checkout, not a newly initialized folder inside the extracted ZIP. Run the following and share non-secret output; redact any embedded credentials in remote URLs.

```powershell
git status --short
git remote -v
git branch --show-current
git log -8 --oneline
git tag --list
```

If there is no checkout, clone the confirmed repository into a separate directory. Do not replace `.git`, overwrite teammate changes, or reset/force-push. Check working tree is clean before branching. For Task 4d, the verified working branch is already `docs/final-integration`, based on `e80a6aa064db79ae3ba9c87e94ef3888c430ecd8`; do not create a second branch for this task. For future tasks, create a new task-specific branch from the latest reviewed default branch. Compare files individually against the extracted candidate; use `git diff --stat` and `git diff` before staging. Stage reviewed paths explicitly (`git add -- <reviewed paths>`), never indiscriminately `git add .` on the submission ZIP. `git diff --cached --name-only` and `git diff --cached` are mandatory before commit. Keep local-only PDFs, archives, credentials, screenshots, personal transcripts, virtual environments and raw live reports out of public commits. A file already tracked will not be protected by `.gitignore`.

## 4. Proposed real issue backlog (create only after repository confirmation)

| Workstream | Requirements | Acceptance evidence |
|---|---|---|
| Reconcile canonical docs and SRS | SE-1/2/3/4/6/7, PR-1–4/6, NFR-DOC | Review README/API/diagrams/ADRs and source paths; original SRS unchanged |
| Traceability and genuine review history | SE-5, PR-5/8/9/11, SB-1/5/6 | Fill actual issue/PR URLs; member-authored notes and reviewed PRs |
| CI gates and secret/privacy review | PR-10, TQ-5, TQ-SEC, NFR-SEC | Actual offline Actions run, separate live key-only check if enabled, human privacy review |
| Evaluate latency targets | NFR-PERF, TR-5, OPEN-10 | Team records target agreement or changes; distinguish pilot from p95 |
| Review ranking labels and retrieval limitations | NFR-ACC, TR-7, OPEN-12 | Independent rater reviews labels; note sparse fixture FR-1 and limited live sample |
| Decide deployment scope | NFR-SCAL, TR-6 | Explicit team/instructor agreement or real multi-user implementation/testing |
| Final skill evidence and release | SK-1–3, TQ-7, PR-11, stage 4 | Run final local-check/skills, demonstrate trace walkthrough, release only after sign-off |

## 5. CI plan and local checks

`.github/workflows/ci.yml` runs on pull requests and pushes to `main`/`master`. It uses Python 3.12 and the recorded provider, installs project requirements and Ruff, runs the restricted Ruff checks (`E9,F63,F7,F82`), secret scanner, Skills validator, Brain validator, `scripts/local_check.py`, pytest, `scripts/phase5_verify.py` and `scripts/phase5_refine_scratch.py`. The separate `.github/workflows/live-api.yml` is manual-dispatch-only. The separate `.github/workflows/live-api.yml` is manual-dispatch-only. It passes the `YOUTUBE_API_KEY` repository secret to `scripts/live_check.py` as `YT_API_KEY`. The script requires that key, dispatches `get_video_details` for `YT_TEST_VIDEO_ID` (default `dQw4w9WgXcQ`), and constructs `QuotaGuard(3)`. This is a quota-guard limit of 3; do not describe it as three retries or three API calls. The workflow has `contents: read` permission. Never grant OAuth or write permission in CI; do not add a new Google project for extra quota. If the secret is absent the live workflow is not validated; report its status honestly. Workflow YAML syntax and the corresponding local Ruff command were checked successfully for this candidate. Remote execution must still be verified using the actual Actions run URL and status.

Local PowerShell (existing interpreter configured in Execution Guide):

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
$env:YT_CONFIG_PATH = (Resolve-Path config.toml).Path
$env:YT_PROVIDER = 'recorded'
Remove-Item Env:YT_FIXTURES_DIR -ErrorAction SilentlyContinue
& $py scripts/local_check.py
& $py scripts/phase5_verify.py
& $py scripts/phase5_refine_scratch.py
& $py scripts/validate_brain.py
& $py scripts/validate_skills.py
& $py scripts/secret_scanner.py
& $py -m ruff check --select E9,F63,F7,F82 src/yt_mcp scripts tests
```

Ruff is a development dependency; install it in a development environment if absent. No runtime dependency changes needed. After PR creation, check the actual Actions log, fix failures via reviewed commits, and link actual results to traceability. Do not enable a scheduled live workflow with credentials until the team explicitly approves its budget and secret restrictions.

## 6. Release checklist (mixed status; verify each gate at release time)

- Repository identity, private visibility and default branch `main` have been verified. Reconfirm permissions before release.
- Review actual contribution history and independent approvals. PR #47 (Task 4c) was merged and approved. PR #14 is a historical exception: it was merged without a recorded human approval. Do not retrospectively describe it as reviewed. The Markdown and CSV traceability files currently contain 177 synchronized records; unresolved evidence remains marked pending.
- Team decides target/label/scope acceptance, records it in ADR/issues and documents open risks.
- The verified `main` CI run for base commit `e80a6aa064db79ae3ba9c87e94ef3888c430ecd8` succeeded (run `46682894851`). PR #47 was merged and approved, with its `validate-and-test` check passing. Task 4d is now submitted as PR #49; its GitHub check succeeded and independent verification is complete for commit `259131e255dde7d3b903b7d992e3f2a9a11c312a`. Formal PR acceptance and merge remain pending.
- Review public/private artifact boundaries. Tag the approved commit only after merge, e.g. `v1.3.1` if unused; if already present choose a new agreed release tag, never move a published tag. Push tag with normal permissions after approval, create release notes from CHANGELOG, link the actual release. Do not imply version change for docs-only work.

## 7. Requirement walkthrough example

FR-5.8 → actual issue (pending) → actual reviewed PR (pending) → `brain/resources/playlist-approval-invariant.md` → ADR-015 → `src/yt_mcp/approval.py`, `services/persistent_proposals.py`, `tools/registry.py` → `tests/test_phase4_compliance.py` (CanonicalSkillTests, WriteReceiptTests) → `skills/video-to-playlist/SKILL.md` → Phase 5 live receipt summary. This is a valid local evidence chain; missing real links remain missing until the team supplies them.

The Phase 7 consistency gate `python scripts/phase7_docs_check.py` compares nine documented tool schemas with canonical definitions, checks 165 formal requirement IDs and 12 open tracking IDs (177 unique traceability records), validates 43 active Brain note frontmatter records, checks current ADR and five skill citation targets, and parses workflow YAML. Run it in recorded environment. Legacy notes with incomplete historical metadata are explicitly marked rather than assigned invented dates/authors. Schema validation and passing local tests do not imply semantic review or actual remote CI execution.

## Task 4d Handoff Update — 2 December 2026

Task 4d has now been submitted as PR #49 from `docs/final-integration`. Its GitHub check succeeded. The earlier handoff statement that the Task 4d PR had not yet been submitted is historical.

Corrections included:
- Restored `python -m pytest -q` in `.github/workflows/ci.yml`.
- Retained the Phase 7 documentation check.
- Added four `analyze_playlist` invalid-identifier regression tests.
- Focused compliance verification: 46 passed, 1 skipped, 6 subtests passed in 4.24 seconds.

**Required before merge:** formal PR #49 acceptance and explicit human approval. Do not infer approval from a successful GitHub check or from independent verification alone.

Preserve the historical governance gap for PR #14: it was merged without a recorded human approval. Canonical ADR ratification, ranking and performance target acceptance, broader live validation and final MCP client demonstration remain outstanding. No production readiness or release approval is claimed.
