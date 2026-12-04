"""Local-Check verification script executing the 5 mandatory check steps (SK-2, SDLC 3)."""

from __future__ import annotations

import compileall
import json
import sys
from pathlib import Path

# Add src and project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "src"))

import subprocess
import os
# Both subprocesses explicitly select recorded mode.


def run_step_1_build() -> bool:
    """Step 1: Build the project (compile python source files)."""
    src_dir = ROOT_DIR / "src"
    tests_dir = ROOT_DIR / "tests"
    success_src = compileall.compile_dir(src_dir, quiet=1)
    success_tests = compileall.compile_dir(tests_dir, quiet=1)
    return bool(success_src and success_tests)


def run_step_2_tests() -> bool:
    """Step 2: Run automated test suite offline."""
    env = dict(os.environ, PYTHONPATH=str(ROOT_DIR / "src"), YT_PROVIDER="recorded")
    env.pop("YT_FIXTURES_DIR", None)
    try:
        result = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"],
                                cwd=ROOT_DIR, env=env, timeout=180)
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        print("Automated test suite failed to start or timed out.")
        return False


def run_step_3_start_server():
    """Exercise real stdio initialization and fetch in a bounded subprocess."""
    env = dict(os.environ, PYTHONPATH=str(ROOT_DIR / 'src'), YT_PROVIDER='recorded')
    env.pop('YT_FIXTURES_DIR', None)
    requests = [
        {'jsonrpc':'2.0','id':1,'method':'initialize','params':{}},
        {'jsonrpc':'2.0','method':'notifications/initialized'},
        {'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'get_video_details','arguments':{'video':'synth_vid01'}}},
    ]
    try:
        result = subprocess.run([sys.executable,'-m','yt_mcp.server'], cwd=ROOT_DIR, env=env,
            input='\n'.join(map(json.dumps,requests))+'\n', capture_output=True, text=True, timeout=30)
        responses = {r.get('id'):r for r in map(json.loads,result.stdout.splitlines())}
        return result.returncode == 0 and 'result' in responses.get(1,{}), responses.get(2,{})
    except (OSError, ValueError, subprocess.TimeoutExpired):
        print('Server start or read timed out/failed.')
        return False, {}


def run_step_4_readonly_fetch(res) -> bool:
    """Validate the real subprocess's read-only fetch response."""
    try:
        if 'result' not in res or res['result'].get('isError'):
            return False
        data = json.loads(res['result']['content'][0]['text'])
        return data.get('ok',False) and data.get('data',{}).get('video_id') == 'synth_vid01'
    except (ValueError, KeyError, IndexError, TypeError):
        return False


def main() -> int:
    print("=" * 60)
    print("  YouTube Video Intelligence MCP — Local Check Verification")
    print("=" * 60)

    steps = [
        ("Step 1: Build & Syntax Check", False),
        ("Step 2: Automated Test Suite", False),
        ("Step 3: Start Local Server", False),
        ("Step 4: Read-Only Tool Invocation", False),
        ("Step 5: Status Reporting", False),
    ]

    # Step 1
    s1_ok = run_step_1_build()
    steps[0] = (steps[0][0], s1_ok)

    # Step 2
    s2_ok = run_step_2_tests() if s1_ok else False
    steps[1] = (steps[1][0], s2_ok)

    # Step 3
    s3_ok, fetch_response = run_step_3_start_server() if s2_ok else (False, {})
    steps[2] = (steps[2][0], s3_ok)

    # Step 4
    s4_ok = run_step_4_readonly_fetch(fetch_response) if s3_ok else False
    steps[3] = (steps[3][0], s4_ok)

    # Step 5
    s5_ok = all([s1_ok, s2_ok, s3_ok, s4_ok])
    steps[4] = (steps[4][0], s5_ok)

    print("\nVerification Results:")
    print("-" * 60)
    for name, status in steps:
        tag = "[ PASS ]" if status else "[ FAIL ]"
        print(f"  {tag}  {name}")
    print("-" * 60)

    if s5_ok:
        print("\nAll 5 verification steps PASSED successfully.")
        return 0
    else:
        print("\nVerification FAILED on one or more steps.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
