---
title: local-check
tags: [historical]
record_status: historical-metadata-incomplete
---
# Local-Check Skill Protocol

**Requirement Trace:** SK-2, SDLC 3, T-09  
**Related Notes:** [[agent-skills-format]], [[provider-interface]]

## Objective
Provide developers and AI agents with an automated, fast, offline-first command to verify that the project is completely operational on a team member's workstation before submitting PRs or reviews.

## The 5 Sequential Steps

1. **Build Step:**
   - Verify environment integrity, compile/syntax check all Python source files (`python -m compileall src tests`).
2. **Automated Test Suite Step:**
   - Execute the unit, integration, security, and negative test suites using `python -m unittest discover tests`.
   - All tests must pass with zero failures and zero network access.
3. **Local Server Start Step:**
   - Launch the MCP server instance in a test process or subprocess.
4. **Read-Only Fetch Step:**
   - Connect a test client and invoke one read-only endpoint (e.g. `get_quota_status` or cached/fixture `get_video_details`).
   - Must consume 0 live quota units.
5. **Status Reporting Step:**
   - Output structured PASS/FAIL status for each of the 5 steps and an overall exit code (0 for success, non-zero for failure).

- Current related note: [[reliability-and-evaluation-gates]].
