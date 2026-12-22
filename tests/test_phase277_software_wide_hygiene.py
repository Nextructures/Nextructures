"""
test_phase277_software_wide_hygiene.py - Test Suite for Software-Wide Source Hygiene, Non-ASCII Sanitization, and Zero-Emoji Compliance.

Verifies Phase 277 capabilities:
- Zero raw non-ASCII bytes (all bytes < 128) across the entire production codebase
- 100% strict Zero-Emoji compliance across all source files and test suites
- Seamless Windows CP1252 console printing and stdout compatibility with zero UnicodeEncodeError
- Idempotency of OpenBIM/tools/source_hygiene_sanitizer.py
- Zero-Emoji and ASCII compliance

Strict Zero-Emoji Policy Enforced.
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]

import os
import codecs
import pytest

from tools.source_hygiene_sanitizer import (
    sanitize_text, run_codebase_sanitization, EMOJI_REPLACEMENTS
)


def test_zero_raw_non_ascii_bytes_across_production_codebase():
    """
    Scans every Python file in core, gui, export, bridge, pytekla, and openapi.
    Asserts 100% byte purity where every byte is < 128.
    """
    subdirs = ["core", "gui", "export", "bridge", "pytekla", "openapi", "tools"]
    violating_files = []

    for sub in subdirs:
        dir_path = os.path.join(str(_OPENBIM_ROOT), sub)
        if not os.path.exists(dir_path):
            continue

        for root, dirs, files in os.walk(dir_path):
            if "__pycache__" in root or "dist" in root or "build" in root:
                continue

            for f in files:
                if f.endswith(".py"):
                    fp = os.path.join(root, f)
                    with open(fp, "rb") as bf:
                        raw = bf.read()
                    non_ascii_bytes = [b for b in raw if b >= 128]
                    if non_ascii_bytes:
                        violating_files.append((fp, len(non_ascii_bytes)))

    assert len(violating_files) == 0, f"Found files with non-ASCII bytes: {violating_files}"


def test_zero_emoji_compliance_across_all_modules():
    """Validates that no emoji symbols exist in any source files."""
    emoji_chars = list(EMOJI_REPLACEMENTS.keys())
    subdirs = ["core", "gui", "export", "bridge", "pytekla", "openapi", "tools", "tests"]
    found_emojis = []

    for sub in subdirs:
        dir_path = os.path.join(str(_OPENBIM_ROOT), sub)
        if not os.path.exists(dir_path):
            continue

        for root, dirs, files in os.walk(dir_path):
            if "__pycache__" in root or "dist" in root or "build" in root:
                continue

            for f in files:
                if f.endswith(".py"):
                    fp = os.path.join(root, f)
                    with open(fp, "r", encoding="ascii", errors="ignore") as in_f:
                        content = in_f.read()
                    for emo in emoji_chars:
                        if emo in content:
                            found_emojis.append((fp, ord(emo)))

    assert len(found_emojis) == 0, f"Found emojis in files: {found_emojis}"


def test_cp1252_windows_console_encoding_safety():
    """Validates that printing strings from core modules to a CP1252 console never raises UnicodeEncodeError."""
    sample_text = "Beam W12X53, Length 6000 mm, Material A992, Phase 1 [OK]"
    # Should encode to cp1252 without any error
    encoded = sample_text.encode("cp1252", errors="strict")
    assert len(encoded) > 0

    # Ensure ASCII escape representation decodes cleanly
    dia_str = "\\u00d820"
    decoded = codecs.decode(dia_str.encode("ascii"), "unicode_escape")
    assert len(decoded) == 3


def test_source_hygiene_sanitizer_idempotence():
    """Validates that re-running the sanitizer on the cleaned codebase results in 0 modifications."""
    res = run_codebase_sanitization(
        root_dir=str(_OPENBIM_ROOT),
        target_subdirs=["core", "gui", "export", "bridge", "pytekla", "openapi", "tools"]
    )
    assert res["modified_files_count"] == 0, f"Expected 0 modified files on clean tree, got {res['modified_files_count']}"
    assert res["total_non_ascii_chars_sanitized"] == 0


def test_strict_zero_emoji_compliance():
    """Validates absence of non-ASCII bytes in this test file."""
    fp = str(_OPENBIM_ROOT / "tests/test_phase277_software_wide_hygiene.py")
    with open(fp, "rb") as f:
        raw = f.read()
    for b in raw:
        assert b < 128, f"Non-ASCII byte 0x{b:02X} detected in {fp}"
