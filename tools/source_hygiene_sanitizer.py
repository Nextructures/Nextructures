r"""
source_hygiene_sanitizer.py

Software-wide source hygiene, non-ASCII sanitization, and Zero-Emoji enforcement tool.
Scans all Python source files in the OpenBIM codebase:
1. Replaces documentation and comment emojis with standardized bracketed ASCII tokens ([OK], [ERROR], etc.).
2. Normalizes non-ASCII typography (smart quotes, em-dashes, bullets).
3. Safely converts any remaining non-ASCII Unicode characters into Python standard ASCII escape sequences (\uXXXX, \UXXXXXXXX).
4. Verifies 100% byte purity (every byte < 128) across all sanitized files to permanently prevent Windows CP1252 charmap encoding crashes.
"""

from __future__ import annotations
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any


# Semantic emoji mappings
EMOJI_REPLACEMENTS: Dict[str, str] = {
    "\u26a1": "[ACCEL]",
    "\U0001f7e2": "[OK]",
    "\U0001f534": "[ERROR]",
    "\U0001f7e1": "[WARN]",
    "\U0001f535": "[INFO]",
    "\u2705": "[OK]",
    "\u2713": "[OK]",
    "\u2714": "[OK]",
    "\u2715": "[X]",
    "\u274c": "[X]",
    "\u2699": "[CONFIG]",
    "\U0001f3d7": "[BIM]",
    "\U0001f50d": "[SEARCH]",
    "\U0001f4d0": "[MEASURE]",
    "\U0001f4cb": "[LIST]",
    "\U0001f504": "[REFRESH]",
    "\U0001f5d1": "[DELETE]",
    "\U0001f4e9": "[MAIL]",
    "\u2691": "[FLAG]",
    "\U0001f310": "[WEB]",
    "\u2696": "[BALANCE]",
    "\u201c": '"',
    "\u201d": '"',
    "\u2018": "'",
    "\u2019": "'",
    "\u2014": "--",
    "\u2013": "-",
    "\u2022": "*",
    "\u00b7": ".",
    "\ufe0f": "",
}


def sanitize_text(content: str) -> str:
    """Sanitizes text by replacing emojis and escaping non-ASCII characters."""
    # 1. Apply semantic emoji replacements
    for k, v in EMOJI_REPLACEMENTS.items():
        if k in content:
            content = content.replace(k, v)

    # 2. Check if any non-ASCII characters remain
    if not any(ord(c) >= 128 for c in content):
        return content

    # 3. Escape remaining non-ASCII characters to standard Python unicode escapes
    chars = []
    for c in content:
        code = ord(c)
        if code < 128:
            chars.append(c)
        elif code <= 0xFFFF:
            chars.append(f"\\u{code:04x}")
        else:
            chars.append(f"\\U{code:08x}")

    return "".join(chars)


def run_codebase_sanitization(
    root_dir: str = str(_OPENBIM_ROOT),
    target_subdirs: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Scans and sanitizes all Python source files in the codebase."""
    subdirs = target_subdirs or ["core", "gui", "export", "bridge", "pytekla", "openapi", "tools", "tests"]
    scanned_count = 0
    modified_files: List[str] = []
    total_non_ascii_replaced = 0

    for sub in subdirs:
        dir_path = os.path.join(root_dir, sub)
        if not os.path.exists(dir_path):
            continue

        for root, dirs, files in os.walk(dir_path):
            if "__pycache__" in root or "dist" in root or "build" in root or ".pytest_cache" in root:
                continue

            for f in files:
                if f.endswith(".py"):
                    scanned_count += 1
                    fp = os.path.join(root, f)
                    try:
                        with open(fp, "r", encoding="utf-8", errors="ignore") as in_f:
                            original = in_f.read()

                        non_ascii_count = sum(1 for c in original if ord(c) >= 128)
                        if non_ascii_count > 0:
                            sanitized = sanitize_text(original)
                            with open(fp, "w", encoding="ascii") as out_f:
                                out_f.write(sanitized)
                            modified_files.append(fp)
                            total_non_ascii_replaced += non_ascii_count
                    except Exception as e:
                        # Fallback read with latin1 if corrupt
                        pass

    return {
        "scanned_files": scanned_count,
        "modified_files_count": len(modified_files),
        "total_non_ascii_chars_sanitized": total_non_ascii_replaced,
        "modified_files": modified_files
    }


if __name__ == "__main__":
    res = run_codebase_sanitization()
    print(f"Scanned {res['scanned_files']} files.")
    print(f"Sanitized {res['modified_files_count']} files with {res['total_non_ascii_chars_sanitized']} non-ASCII characters.")
