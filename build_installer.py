"""
build_installer.py

Master Automated Build Pipeline for Nextructures 2026.
Executes:
1. PyTest suite validation.
2. PyInstaller standalone compilation (nextructures_2026.spec).
3. Inno Setup Windows installer compilation (Nextructures_2026_Setup.iss).
4. Portable ZIP fallback if Inno Setup compiler is not yet installed.
5. SHA-256 checksum calculation & release manifest generation (latest.json).
"""

import os
import sys
import json
import time
import shutil
import hashlib
import zipfile
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Tuple

# Ensure stdout and stderr handle utf-8 safely on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from core.version import (
    APP_NAME,
    APP_EDITION,
    __version__,
    DISPLAY_VERSION,
    GITHUB_REPO,
)


def print_banner(msg: str):
    print("\n" + "=" * 64)
    print(f"  {msg}")
    print("=" * 64)


def compute_sha256(filepath: Path) -> str:
    """Computes hexadecimal SHA-256 checksum of a file."""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(1024 * 1024):
            hasher.update(chunk)
    return hasher.hexdigest().lower()


def find_iscc() -> Optional[Path]:
    """Locates Inno Setup 6 Command Line Compiler (ISCC.exe)."""
    # 1. Check PATH
    iscc_path = shutil.which("iscc")
    if iscc_path:
        return Path(iscc_path)

    # 2. Check standard Windows installation directories
    candidate_paths = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Inno Setup 6" / "ISCC.exe",
    ]
    for p in candidate_paths:
        if p.exists() and p.is_file():
            return p
    return None


def run_oss_compliance_check() -> bool:
    print_banner("Compliance Gate: Scanning for Proprietary DLLs & Secrets")
    checker = PROJECT_ROOT / "scripts" / "check_oss_compliance.py"
    if not checker.exists():
        print(f"[ERROR] Compliance checker missing: {checker}")
        return False
    res = subprocess.run([sys.executable, str(checker)], cwd=str(PROJECT_ROOT))
    return res.returncode == 0


def run_tests() -> bool:
    print_banner("Step 1: Running Test Suite (pytest)")
    res = subprocess.run([sys.executable, "-m", "pytest", "tests/"])
    return res.returncode == 0


def build_pyinstaller() -> bool:
    print_banner("Step 2: Compiling Standalone Binary with PyInstaller")
    spec_file = PROJECT_ROOT / "nextructures_2026.spec"
    if not spec_file.exists():
        print(f"[ERROR] Spec file not found at {spec_file}")
        return False

    cmd = [sys.executable, "-m", "PyInstaller", str(spec_file), "--noconfirm"]
    res = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    if res.returncode != 0:
        print("[ERROR] PyInstaller compilation failed!")
        return False
    print("[OK] PyInstaller build complete -> dist/Nextructures_2026/")
    return True


def create_portable_zip(source_dir: Path, output_zip: Path) -> Tuple[int, str]:
    print_banner("Step 3: Creating Portable Standalone ZIP Archive")
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(source_dir):
            for file in files:
                full_path = Path(root) / file
                rel_path = full_path.relative_to(source_dir.parent)
                zf.write(full_path, rel_path)
    size = output_zip.stat().st_size
    sha = compute_sha256(output_zip)
    print(f"[OK] Portable ZIP archive created: {output_zip} ({size / (1024*1024):.1f} MB)")
    return size, sha


def compile_inno_setup(iscc_bin: Path) -> Optional[Path]:
    print_banner("Step 3: Compiling Windows Installer (Inno Setup 6)")
    iss_script = PROJECT_ROOT / "installer" / "Nextructures_2026_Setup.iss"
    if not iss_script.exists():
        print(f"[ERROR] ISS script not found at {iss_script}")
        return None

    cmd = [str(iscc_bin), str(iss_script)]
    res = subprocess.run(cmd, cwd=str(PROJECT_ROOT / "installer"))
    if res.returncode != 0:
        print("[ERROR] Inno Setup compiler failed!")
        return None

    setup_exe = PROJECT_ROOT / "dist" / "installer" / "Nextructures_2027_V7.0_Setup.exe"
    if setup_exe.exists():
        print(f"[OK] Setup executable created: {setup_exe}")
        return setup_exe
    return None


def generate_manifest(
    target_file: Path,
    target_url: str,
    output_manifest_path: Path,
) -> Dict:
    print_banner("Step 4: Generating Release Manifest (latest.json)")
    file_size = target_file.stat().st_size
    sha256_hash = compute_sha256(target_file)

    release_date = datetime.now().strftime("%Y-%m-%d")
    manifest_data = {
        "version": __version__,
        "release_date": release_date,
        "title": f"{DISPLAY_VERSION} Release v3 (v{__version__})",
        "release_notes": (
            f"- Nextructures 2026 Production Release v3 (v{__version__})\n"
            "- Unified Single Top Toolbar: Modern Ribbon with Integrated Tools Dropdown (Classic Menubar Hidden)\n"
            "- Tekla Animated Sliding Side Pane Drawer with Smooth In/Out Width Transitions & Pin/Auto-Hide Mode\n"
            "- Floating Mini-Toolbar Proximity Opacity Fading (0.35-1.0) & Glide Positioning\n"
            "- Direct Modification 3D Axial Sliding Constraints & Real-time Delta Dimension Badges\n"
            "- Viewport Auto-Restoration & Empty Workspace Overlay with 1-Click Recovery\n"
            "- Automatic 3D Viewport Suggestion & Extents Fitting on New & Opened Models\n"
            "- High-Performance 55,000+ BIM Entity Interactive 3D Viewport Engine"
        ),
        "download_url": target_url,
        "sha256": sha256_hash,
        "file_size": file_size,
        "mandatory": False,
        "installer_args": ["/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"],
        "min_supported_version": "2026.1.0",
    }

    output_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest_data, f, indent=2)

    print(f"[OK] Manifest generated: {output_manifest_path}")
    print(f"   Target Version: {__version__}")
    print(f"   SHA-256:        {sha256_hash}")
    print(f"   File Size:      {file_size / (1024*1024):.2f} MB")
    print(f"   Download URL:   {target_url}")
    return manifest_data


def main():
    import argparse
    parser = argparse.ArgumentParser(description=f"Build {DISPLAY_VERSION} Distribution & Installer")
    parser.add_argument("--skip-tests", action="store_true", help="Skip pytest suite")
    parser.add_argument("--skip-pyinstaller", action="store_true", help="Skip PyInstaller build")
    parser.add_argument("--portable-only", action="store_true", help="Generate portable ZIP only")
    args = parser.parse_args()

    print_banner(f"Building {DISPLAY_VERSION} (v{__version__}) Production Package")

    # 0. Pre-build OSS compliance gate
    if not run_oss_compliance_check():
        print("[ERROR] OSS compliance check failed! Aborting build.")
        sys.exit(1)

    # 1. Tests
    if not args.skip_tests:
        if not run_tests():
            print("[ERROR] Tests failed! Aborting build. (Use --skip-tests to bypass).")
            sys.exit(1)
    else:
        print("[INFO] Skipping test suite as requested.")

    # 2. PyInstaller
    if not args.skip_pyinstaller:
        if not build_pyinstaller():
            sys.exit(1)

    # Re-run compliance gate against dist/ output to guarantee zero proprietary DLLs leaked
    if not run_oss_compliance_check():
        print("[ERROR] Proprietary DLL or secret detected in build output! Aborting.")
        sys.exit(1)

    dist_app_dir = PROJECT_ROOT / "dist" / "Nextructures_2026"
    installer_out_dir = PROJECT_ROOT / "dist" / "installer"
    installer_out_dir.mkdir(parents=True, exist_ok=True)

    # 3. Installer or Portable
    iscc = None if args.portable_only else find_iscc()
    target_file = None
    target_url = ""

    if iscc:
        print(f"[INFO] Found Inno Setup Compiler: {iscc}")
        setup_exe = compile_inno_setup(iscc)
        portable_zip = installer_out_dir / "Nextructures_2027_V7.0_Setup.zip"
        create_portable_zip(dist_app_dir, portable_zip)
        if setup_exe:
            target_file = setup_exe
            target_url = f"https://github.com/{GITHUB_REPO}/releases/download/v{__version__}/Nextructures_2027_V7.0_Setup.exe"
        else:
            target_file = portable_zip
            target_url = f"https://github.com/{GITHUB_REPO}/releases/download/v{__version__}/Nextructures_2027_V7.0_Setup.zip"
    else:
        if not args.portable_only:
            print("[INFO] Inno Setup compiler (ISCC.exe) not found on system.")
            print("       To enable building .exe installers, run: winget install JRSoftware.InnoSetup")
            print("       Proceeding with standalone portable distribution...")

        portable_zip = installer_out_dir / "Nextructures_2027_V7.0_Setup.zip"
        create_portable_zip(dist_app_dir, portable_zip)
        target_file = portable_zip
        target_url = f"https://github.com/{GITHUB_REPO}/releases/download/v{__version__}/Nextructures_2027_V7.0_Setup.zip"

    # 4. Release Manifest
    if target_file and target_file.exists():
        manifest_path = installer_out_dir / "latest.json"
        generate_manifest(target_file, target_url, manifest_path)

    print_banner("BUILD SUCCESSFUL!")
    print(f"Artifacts ready in: {installer_out_dir.resolve()}")
    print("Files ready to attach to your GitHub Release:")
    for f in installer_out_dir.iterdir():
        print(f"  - {f.name} ({f.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
