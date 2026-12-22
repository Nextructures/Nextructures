"""
publish_release.py

Open-Source GitHub Release helper for Nextructures.
Runs the OSS compliance gate, computes SHA-256 checksums (SHA256SUMS.txt),
and publishes compiled installer artifacts to GitHub Releases using `gh` CLI
(or prints the exact command when `gh` is not installed).
"""

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from core.version import DISPLAY_VERSION, GITHUB_REPO, __version__


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest().lower()


def main() -> None:
    parser = argparse.ArgumentParser(description=f"Publish {DISPLAY_VERSION} to GitHub Releases")
    parser.add_argument("--repo", default=GITHUB_REPO, help="GitHub repository (owner/name)")
    parser.add_argument("--tag", default=f"v{__version__}", help="Release tag (e.g. v2026.3.0)")
    parser.add_argument("--draft", action="store_true", help="Create release as draft")
    parser.add_argument("--dry-run", action="store_true", help="Print release command without publishing")
    args = parser.parse_args()

    # Always run OSS compliance gate before publishing
    checker = PROJECT_ROOT / "scripts" / "check_oss_compliance.py"
    if subprocess.run([sys.executable, str(checker)], cwd=str(PROJECT_ROOT)).returncode != 0:
        print("[ERROR] OSS compliance check failed. Refusing to publish.")
        sys.exit(1)

    installer_dir = PROJECT_ROOT / "dist" / "installer"
    candidates = ["Nextructures_2027_V7.0_Setup.exe", "Nextructures_2027_V7.0_Setup.zip", "latest.json"]
    files = [installer_dir / name for name in candidates if (installer_dir / name).is_file()]
    if not files:
        print(f"[ERROR] No release artifacts found in {installer_dir}. Run 'py build_installer.py' first.")
        sys.exit(1)

    checksums_path = installer_dir / "SHA256SUMS.txt"
    checksum_lines = [f"{sha256_file(f)}  {f.name}" for f in files]
    checksums_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    files.append(checksums_path)

    cmd = [
        "gh", "release", "create", args.tag,
        *[str(f) for f in files],
        "--repo", args.repo,
        "--title", f"{DISPLAY_VERSION} ({args.tag})",
        "--generate-notes",
    ]
    if args.draft:
        cmd.append("--draft")

    if args.dry_run or shutil.which("gh") is None:
        print("Release command:")
        print("  " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
        return

    res = subprocess.run(cmd)
    sys.exit(res.returncode)


if __name__ == "__main__":
    main()
