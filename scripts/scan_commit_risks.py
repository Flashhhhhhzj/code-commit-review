#!/usr/bin/env python3
"""Triage changed files for pre-commit review risks.

This script is intentionally conservative: it surfaces candidates for manual
inspection and never decides whether a change is safe.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path


SECRET_PATTERNS = [
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("generic-secret-assignment", re.compile(r"(?i)\b(secret|token|api[_-]?key|password|passwd|pwd)\b\s*[:=]\s*['\"][^'\"]{8,}['\"]")),
    ("bearer-token", re.compile(r"(?i)\bauthorization\b\s*[:=]\s*['\"]?Bearer\s+[A-Za-z0-9._~+/=-]{12,}")),
    ("database-url-with-password", re.compile(r"(?i)\b(?:postgres|mysql|mongodb|redis)://[^:\s]+:[^@\s]+@")),
    ("jwt-like-token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
]

SENSITIVE_NAME_PARTS = {
    ".env",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    "id_rsa",
    "id_dsa",
    "credentials",
    "secret",
    "secrets",
    "passwd",
    "password",
    "token",
}

GENERATED_OR_LOCAL_PARTS = {
    ".DS_Store",
    ".idea/",
    ".vscode/",
    "node_modules/",
    "dist/",
    "build/",
    "coverage/",
    ".pytest_cache/",
    "__pycache__/",
    ".turbo/",
    ".next/",
    ".nuxt/",
}

LOG_OR_DUMP_SUFFIXES = {
    ".log",
    ".dump",
    ".sql",
    ".sqlite",
    ".db",
    ".bak",
    ".tmp",
    ".swp",
}


def run_git(repo: Path, args: list[str]) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True, stderr=subprocess.DEVNULL)


def changed_files(repo: Path, staged: bool, include_untracked: bool) -> list[str]:
    args = ["diff", "--cached", "--name-only"] if staged else ["diff", "--name-only"]
    files = [line.strip() for line in run_git(repo, args).splitlines() if line.strip()]
    if include_untracked and not staged:
        untracked = run_git(repo, ["ls-files", "--others", "--exclude-standard"])
        files.extend(line.strip() for line in untracked.splitlines() if line.strip())
    return sorted(dict.fromkeys(files))


def is_binary(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            chunk = handle.read(2048)
    except OSError:
        return False
    return b"\0" in chunk


def scan_file(repo: Path, rel: str) -> dict:
    full = repo / rel
    normalized = rel.replace(os.sep, "/")
    lower = normalized.lower()
    risks: list[dict] = []

    for part in SENSITIVE_NAME_PARTS:
        if part in lower:
            risks.append({"kind": "sensitive-file-name", "detail": part})

    for part in GENERATED_OR_LOCAL_PARTS:
        if part.lower() in lower:
            risks.append({"kind": "generated-or-local-file", "detail": part})

    if Path(lower).suffix in LOG_OR_DUMP_SUFFIXES:
        risks.append({"kind": "log-dump-or-backup-file", "detail": Path(lower).suffix})

    if not full.exists():
        return {"file": rel, "exists": False, "risks": risks}

    size = full.stat().st_size
    if size > 1024 * 1024:
        risks.append({"kind": "large-file", "detail": f"{size} bytes"})

    if is_binary(full):
        risks.append({"kind": "binary-file", "detail": "binary content"})
        return {"file": rel, "exists": True, "risks": risks}

    try:
        text = full.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {"file": rel, "exists": True, "risks": risks}

    for index, line in enumerate(text.splitlines(), start=1):
        for name, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                risks.append({"kind": "secret-pattern", "detail": name, "line": index})

    return {"file": rel, "exists": True, "risks": risks}


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan changed files for commit review risks.")
    parser.add_argument("--repo", default=".", help="Git repository path")
    parser.add_argument("--staged", action="store_true", help="Scan staged changes only")
    parser.add_argument("--include-untracked", action="store_true", help="Also scan untracked files")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    files = changed_files(repo, args.staged, args.include_untracked)
    results = [scan_file(repo, rel) for rel in files]
    risky = [item for item in results if item["risks"]]

    if args.json:
        print(json.dumps({"files": files, "risky": risky}, ensure_ascii=False, indent=2))
        return 0

    print(f"Changed files scanned: {len(files)}")
    if not risky:
        print("No filename/content risk candidates detected.")
        return 0

    print("Risk candidates:")
    for item in risky:
        print(f"- {item['file']}")
        for risk in item["risks"]:
            location = f":{risk['line']}" if "line" in risk else ""
            print(f"  - {risk['kind']}{location}: {risk['detail']}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
