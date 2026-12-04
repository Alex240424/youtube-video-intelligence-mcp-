"""Secret, token, and personal data scanner for CI checks (Task T-21, NFR-SEC-2, NFR-SEC-5)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Sensitive patterns
SECRET_PATTERNS = [
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}"), "GitHub Token"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{30,}"), "GitHub Fine-Grained Token"),
    (re.compile(r"AIza[0-9A-Za-z-_]{35}"), "Google API Key"),
    (re.compile(r"ya29\.[0-9A-Za-z\-_]{20,}"), "Google OAuth Access Token"),
    (re.compile(r"-----BEGIN (?:(?:RSA|EC|DSA|OPENSSH|ENCRYPTED) )?PRIVATE KEY-----"), "Private Key"),
    (re.compile(r'"client_secret":\s*"[^"]+"'), "OAuth Client Secret"),
    (re.compile(r'"refresh_token":\s*"[^"]+"'), "OAuth Refresh Token"),
    (re.compile(r"1//[A-Za-z0-9_-]{20,}"), "Google OAuth Refresh Token"),
    (re.compile(r"GOCSPX-[A-Za-z0-9_-]{20,}"), "Google OAuth Client Secret"),
]

# Personal data patterns in test fixtures
PERSONAL_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", re.IGNORECASE), "Personal Email Address"),
]

IGNORED_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "env"}
ALLOWED_EXTENSIONS = {".py", ".json", ".md", ".yaml", ".yml", ".txt", ".toml", ".ini", ".cfg", ".env", ".ps1", ".sh", ".csv", ".log", ".pem", ".key", ".xml", ".html"}


def scan_file(file_path: Path) -> list[str]:
    violations = []
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        return [f"Could not read {file_path}: {e}"]

    # Secret scanning
    for regex, name in SECRET_PATTERNS:
        matches = regex.findall(content)
        if matches:
            violations.append(f"Found {name} pattern in {file_path}")

    if file_path.suffix.lower() in {'.env', '.ini', '.cfg', '.toml', '.sh', '.ps1'} or file_path.name.startswith('.env'):
        assignment = re.compile(r'(?im)^\s*(?:export\s+|\$env:)?(?:YT_API_KEY|GOOGLE_API_KEY|CLIENT_SECRET|REFRESH_TOKEN|ACCESS_TOKEN)\s*=\s*([^\r\n#]+)')
        for value in assignment.findall(content):
            value = value.strip().strip('"\'')
            if value and not value.startswith(('$', '<', '${', 'YOUR_', 'REPLACE_', 'example', 'placeholder')):
                violations.append(f"Potential credential assignment in {file_path}")
                break
    # Personal data check in tests/fixtures
    if "fixtures" in str(file_path).lower():
        for regex, name in PERSONAL_PATTERNS:
            matches = regex.findall(content)
            matches = [m for m in matches if not (m.rsplit('@', 1)[-1].lower() in {'example.com', 'example.net', 'example.org'} or m.rsplit('@', 1)[-1].lower().endswith(('.example', '.invalid', '.test')))]
            if matches:
                violations.append(f"Found {name} in fixture file {file_path}: [redacted]")

    return violations


def scan_directory(root_dir: Path) -> list[str]:
    all_violations = []
    for p in root_dir.rglob("*"):
        if any(part in IGNORED_DIRS for part in p.relative_to(root_dir).parts):
            continue
        if p.is_symlink():
            all_violations.append(f"Unexpected symlink: {p}")
            continue
        if p.is_dir():
            continue
        if p.suffix.lower() in {'.sqlite', '.sqlite3', '.db', '.zip', '.pkl'} or p.name.lower() in {'tokens.json', 'client_secret.json', 'credentials.json'}:
            all_violations.append(f"Unreviewed private-state or archive file: {p}")
        elif p.suffix.lower() in ALLOWED_EXTENSIONS or p.name.startswith('.env'):
            violations = scan_file(p)
            all_violations.extend(violations)
    return all_violations


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    violations = scan_directory(root)
    if violations:
        print("[!] Secret and Personal Data Scanner detected violations:")
        for v in violations:
            print(f"  - {v}")
        return 1
    print("[OK] Secret & Personal Data Scanner passed: 0 violations found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
