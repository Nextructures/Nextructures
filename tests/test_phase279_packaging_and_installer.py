"""
test_phase279_packaging_and_installer.py - Test Suite for Standalone Packaging & Inno Setup Installer.

Verifies Phase 279 capabilities:
- PyInstaller specification (nextructures_2026.spec) completeness and syntax
- Bundling of core, gui, viewport, export, bridge, pytekla, and parity certificates
- Inno Setup installer script (Nextructures_2026_Setup.iss) configuration
- SHA-256 manifest calculation and release pipeline helpers in build_installer.py
- Zero-Emoji and ASCII compliance

Strict Zero-Emoji Policy Enforced.
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]

import os
import ast
import hashlib
from pathlib import Path
import pytest

from build_installer import compute_sha256, find_iscc


def test_pyinstaller_spec_structure_and_datas():
    """Validates PyInstaller spec file bundles all required modules and certificates."""
    spec_path = Path(str(_OPENBIM_ROOT / "nextructures_2026.spec"))
    assert spec_path.exists()

    with open(spec_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Verify python syntax of spec file
    ast.parse(content)

    # Verify essential bundled directories and data files
    assert "'core'" in content
    assert "'gui'" in content
    assert "'export'" in content
    assert "'bridge'" in content
    assert "'pytekla'" in content
    assert "tekla_2022_ecosystem_parity_certificate.json" in content

    # Verify hidden imports
    assert "gui.viewport" in content
    assert "pytekla" in content
    assert "bridge" in content


def test_inno_setup_script_configuration():
    """Validates Inno Setup compiler script configuration."""
    iss_path = Path(str(_OPENBIM_ROOT / "installer/Nextructures_2026_Setup.iss"))
    assert iss_path.exists()

    with open(iss_path, "r", encoding="utf-8") as f:
        iss_text = f.read()

    assert "AppName" in iss_text
    assert "Nextructures 2026" in iss_text
    assert "OutputBaseFilename=Nextructures_2026_Setup" in iss_text
    assert "Compression=lzma2/ultra64" in iss_text
    assert "SolidCompression=yes" in iss_text
    assert r'Source: "..\dist\Nextructures_2026\*"' in iss_text


def test_sha256_checksum_calculator():
    """Validates SHA-256 calculation for release manifest verification."""
    test_file = Path(str(_OPENBIM_ROOT / "README.md"))
    assert test_file.exists()

    sha = compute_sha256(test_file)
    assert len(sha) == 64
    assert all(c in "0123456789abcdef" for c in sha)

    # Cross-check with standard hashlib
    hasher = hashlib.sha256()
    with open(test_file, "rb") as f:
        hasher.update(f.read())
    assert sha == hasher.hexdigest().lower()


def test_build_installer_helpers():
    """Validates build installer compiler locator and environment inspection."""
    # find_iscc should either find the compiler or return None safely without raising exceptions
    iscc = find_iscc()
    assert iscc is None or isinstance(iscc, Path)


def test_strict_zero_emoji_compliance():
    """Validates absence of non-ASCII bytes in packaging files."""
    files_to_check = [
        str(_OPENBIM_ROOT / "nextructures_2026.spec"),
        str(_OPENBIM_ROOT / "build_installer.py"),
        str(_OPENBIM_ROOT / "installer/Nextructures_2026_Setup.iss"),
        str(_OPENBIM_ROOT / "tests/test_phase279_packaging_and_installer.py")
    ]
    for fp in files_to_check:
        with open(fp, "rb") as f:
            raw = f.read()
        for b in raw:
            assert b < 128, f"Non-ASCII byte 0x{b:02X} detected in {fp}"
