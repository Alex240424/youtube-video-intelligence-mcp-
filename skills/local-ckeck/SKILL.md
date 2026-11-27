---
name: local-check
description: Confirm that the project works locally by building, running tests, launching the server, and executing a dry-run fetch.
---

# Local Check Skill

## Overview
This skill executes the mandatory 5-step local health check before committing code or submitting pull requests, verifying that the project builds, all tests pass offline, the server starts, and a read-only endpoint responds.

## The 5 Verification Steps
1. **Step 1: Build the Project**
   - Run compilation and syntax validation: `python -m compileall src tests`.
   - Ensure zero syntax or import errors.
2. **Step 2: Run Automated Test Suite**
   - Run complete offline test suite: `python -m unittest discover tests`.
   - Ensure 100% pass rate with zero network calls and 0 quota consumed.
3. **Step 3: Start Local Server**
   - Launch the MCP server instance in a subprocess or test harness in offline fixture mode.
4. **Step 4: Invoke Read-Only Endpoint**
   - Dispatch a read-only tool invocation (e.g. `get_quota_status` or cached/fixture `get_video_details`).
   - Verify valid structured response shape with 0 quota burned.
5. **Step 5: Report Status**
   - Display a status table showing PASS/FAIL for all 5 steps.
   - Return overall success exit code (0) if all pass.

## Execution
Run directly via the helper script:
```bash
python scripts/local_check.py
```

## Distilled Note Citation
This skill cites and complies with [[local-check]] and [[provider-interface]].
