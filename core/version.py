"""
core/version.py

Central Version & Application Metadata Hub for Nextructures 2026.
Provides single source of truth for versions, release branding, and dynamic update endpoint resolution.
"""

import os
import re
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

try:
    from packaging.version import parse as parse_version
except ImportError:
    class _FallbackVersion:
        """Minimal SemVer-compatible comparable version used when packaging is absent."""

        def __init__(self, raw: str) -> None:
            text = str(raw).strip().lstrip("vV").split("+", 1)[0]
            core, _, pre = text.partition("-")
            nums = []
            for token in core.split("."):
                match = re.match(r"\d+", token)
                nums.append(int(match.group()) if match else 0)
            while len(nums) < 4:
                nums.append(0)
            if pre:
                ids = tuple(
                    (0, int(part)) if part.isdigit() else (1, part.lower())
                    for part in pre.split(".")
                )
                pre_key: Tuple[Any, ...] = (0, ids)
            else:
                pre_key = (1,)
            self._key = (tuple(nums), pre_key)

        def __eq__(self, other: object) -> bool:
            return isinstance(other, _FallbackVersion) and self._key == other._key

        def __lt__(self, other: "_FallbackVersion") -> bool:
            return self._key < other._key

        def __le__(self, other: "_FallbackVersion") -> bool:
            return self._key <= other._key

        def __gt__(self, other: "_FallbackVersion") -> bool:
            return self._key > other._key

        def __ge__(self, other: "_FallbackVersion") -> bool:
            return self._key >= other._key

    parse_version = _FallbackVersion  # type: ignore[assignment]

APP_NAME: str = "Nextructures"
APP_EDITION: str = "2027 V7.0"
__version__: str = "2027.7.0"
DISPLAY_VERSION: str = f"{APP_NAME} {APP_EDITION}"
APP_TITLE: str = f"{APP_NAME} {APP_EDITION} -- Open-Source 3D Structural Steel & Concrete BIM Platform"
APP_PUBLISHER: str = "Khalid Ragab & Nextructures Contributors"
APP_AUTHOR: str = "Khalid Ragab"
APP_AUTHOR_EMAIL: str = "khalidragab0101@gmail.com"
COPYRIGHT: str = "Copyright (c) 2024-2026 Khalid Ragab & Nextructures Contributors"

# Open-Source GitHub Releases endpoint (override via NEXTRUCTURES_GITHUB_REPO or NEXTRUCTURES_UPDATE_URL)
GITHUB_REPO: str = os.environ.get("NEXTRUCTURES_GITHUB_REPO", "Nextructures/Nextructures")
DEFAULT_DOMAIN: str = "github.com"
DEFAULT_UPDATE_URL: str = f"https://github.com/{GITHUB_REPO}/releases/latest/download/latest.json"


def get_version_info() -> Dict[str, Any]:
    """Returns application version information dictionary."""
    return {
        "app_name": APP_NAME,
        "app_edition": APP_EDITION,
        "version": __version__,
        "display_version": DISPLAY_VERSION,
        "app_title": APP_TITLE,
        "publisher": APP_PUBLISHER,
        "copyright": COPYRIGHT,
        "default_domain": DEFAULT_DOMAIN,
        "update_url": get_update_url(),
    }


def get_update_url() -> str:
    """
    Dynamically resolves the update manifest URL.
    Checks (in priority order):
      1. NEXTRUCTURES_UPDATE_URL environment variable
      2. local config/settings if present
      3. DEFAULT_UPDATE_URL
    """
    env_url = os.environ.get("NEXTRUCTURES_UPDATE_URL", "").strip()
    if env_url:
        return env_url

    # Check optional local override file in AppData or workspace
    local_override = os.environ.get("LOCALAPPDATA", "")
    if local_override:
        cfg_path = os.path.join(local_override, "Nextructures", "update_config.json")
        if os.path.exists(cfg_path):
            try:
                import json
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    if "update_url" in cfg and cfg["update_url"]:
                        return cfg["update_url"]
            except Exception:
                pass

    return DEFAULT_UPDATE_URL


def is_newer_version(remote_version_str: str, current_version_str: Optional[str] = None) -> bool:
    """
    Compares remote version against current version using packaging.version (SemVer compatible).
    Returns True if remote version is strictly greater than current version.
    """
    if not remote_version_str:
        return False
    
    current_str = current_version_str or __version__
    try:
        remote_v = parse_version(remote_version_str.strip().lstrip("vV"))
        current_v = parse_version(current_str.strip().lstrip("vV"))
        return remote_v > current_v
    except Exception:
        # Fallback comparison if non-standard string
        return remote_version_str.strip() != current_str.strip()


def get_app_data_dir() -> Path:
    r"""
    Returns the persistent, fully writable per-user data directory for Nextructures.
    On Windows: %LOCALAPPDATA%\Nextructures (e.g. C:\Users\<User>\AppData\Local\Nextructures)
    On Linux/macOS: ~/.nextructures
    Ensures directory exists and handles restricted permissions gracefully.
    """
    local = os.environ.get("LOCALAPPDATA")
    if local:
        p = Path(local) / "Nextructures"
    else:
        p = Path.home() / ".nextructures"
    try:
        p.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return p


def get_temp_dir() -> Path:
    r"""
    Returns a guaranteed writable temporary directory for Nextructures.
    Uses %LOCALAPPDATA%\Nextructures\temp or system %TEMP%\Nextructures.
    """
    try:
        p = get_app_data_dir() / "temp"
        p.mkdir(parents=True, exist_ok=True)
        return p
    except Exception:
        import tempfile
        p = Path(tempfile.gettempdir()) / "Nextructures" / "temp"
        try:
            p.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        return p


def get_output_dir() -> Path:
    r"""
    Returns a guaranteed writable exports/output directory for Nextructures.
    Uses %LOCALAPPDATA%\Nextructures\output or system %TEMP%\Nextructures\output.
    """
    try:
        p = get_app_data_dir() / "output"
        p.mkdir(parents=True, exist_ok=True)
        return p
    except Exception:
        import tempfile
        p = Path(tempfile.gettempdir()) / "Nextructures" / "output"
        try:
            p.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        return p
