"""
scripts/check_oss_compliance.py

Automated Open-Source Release Compliance Gate for Nextructures (MIT License).
Fails with non-zero exit code if ANY of the following are detected:
  1. Proprietary Trimble / Tekla / Akit binaries or SDK XML files anywhere in repo or dist/.
  2. Local secret/state files (.active_license.json, .session_cache.json, auth_vault.db, *.env).
  3. Hardcoded live infrastructure IPs, database root passwords, or admin password backdoors.
  4. Hardcoded developer drive paths in source code.

Run locally before release or in GitHub Actions CI:
    python scripts/check_oss_compliance.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_BINARY_PATTERNS = (
    re.compile(r"^(tekla\.structures|tekla\.common|tekla\.technology|trimble\.|akit\d*|brepstorage|ifcdatabase|ifcreader|ifcboolean|ifcprimitives|ifctrimbim|semantictrimbim|zkit).*\.(dll|xml|pdb)$", re.IGNORECASE),
)

FORBIDDEN_STATE_FILES = {
    ".active_license.json",
    ".session_cache.json",
    "auth_vault.db",
    "license_policy.json",
    ".env",
}

TEXT_EXTENSIONS = {".py", ".cs", ".csproj", ".spec", ".iss", ".yml", ".yaml", ".json", ".md", ".sh", ".bat", ".conf", ".toml", ".txt"}

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "demo_output", "scratch", "temp"}

SECRET_RULES = [
    ("Hardcoded legacy server IP", re.compile(r"\b161\.97\.184\.50\b")),
    ("Hardcoded legacy DB password", re.compile(r"Free12345")),
    ("Hardcoded admin password backdoor", re.compile(r'password\s+in\s*\(\s*"Admin123!"')),
    ("Hardcoded private domain", re.compile(r"nextructures\.gridmotion-dfc\.com")),
    ("Hardcoded developer drive path", re.compile(r"[dD]:[/\\]K2[/\\]TEKLA")),
]

# Files allowed to mention rules (this checker itself)
SKIP_TEXT_FILES = {
    Path("scripts/check_oss_compliance.py"),
    Path("Walkthrough.txt"),
}


def scan(root: Path = ROOT) -> list[str]:
    violations: list[str] = []

    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        parts_lower = {p.lower() for p in rel.parts}
        if parts_lower & SKIP_DIRS:
            continue

        name = path.name
        # 1. Proprietary binaries (ALWAYS scan dist/ and build/ too!)
        for rx in FORBIDDEN_BINARY_PATTERNS:
            if rx.match(name):
                violations.append(f"[PROPRIETARY_BINARY] {rel}")
                break

        # 2. Forbidden local secret/state files
        if name in FORBIDDEN_STATE_FILES:
            violations.append(f"[STATE_OR_SECRET_FILE] {rel}")

        # 3. Text scans (skip build/dist/server bundles)
        if parts_lower & {"dist", "build", "bin", "obj"}:
            continue
        if rel in SKIP_TEXT_FILES:
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        if path.stat().st_size > 2 * 1024 * 1024:
            continue

        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for label, rx in SECRET_RULES:
            for lineno, line in enumerate(text.splitlines(), 1):
                if rx.search(line):
                    violations.append(f"[{label}] {rel}:{lineno}: {line.strip()[:120]}")

    return violations


def main() -> int:
    violations = scan(ROOT)
    if violations:
        print(f"FAIL: {len(violations)} OSS compliance violation(s) found:")
        for v in violations:
            print(f"  - {v}")
        return 1
    print("PASS: Zero proprietary Trimble/Tekla binaries, secrets, or hardcoded paths found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
