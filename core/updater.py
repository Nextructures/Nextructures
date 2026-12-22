"""
core/updater.py

Production-Grade In-App Auto-Updater Engine for Nextructures 2026.
Features:
- Semantic version comparison against remote JSON manifest.
- Non-blocking asynchronous checks & streaming downloads.
- Real-time download progress tracking (speed, ETA, percentage).
- SHA-256 cryptographic checksum verification.
- Windows Inno Setup silent installer handoff (/SILENT /CLOSEAPPLICATIONS).
- Zero external dependencies (uses standard library urllib, hashlib, json).
"""

import os
import sys
import time
import json
import hashlib
import subprocess
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from typing import Optional, Callable, Dict, Any, List, Tuple
from pathlib import Path

from core.version import (
    APP_NAME,
    APP_EDITION,
    __version__,
    get_update_url,
    is_newer_version,
)


@dataclass
class UpdateManifest:
    """Represents release update metadata parsed from latest.json."""
    version: str
    release_date: str = ""
    title: str = ""
    release_notes: str = ""
    download_url: str = ""
    sha256: str = ""
    file_size: int = 0
    mandatory: bool = False
    installer_args: List[str] = field(default_factory=lambda: ["/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"])
    min_supported_version: str = "2026.1.0"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UpdateManifest":
        return cls(
            version=str(data.get("version", "")).strip(),
            release_date=str(data.get("release_date", "")).strip(),
            title=str(data.get("title", f"{APP_NAME} {APP_EDITION} Update")).strip(),
            release_notes=str(data.get("release_notes", "")).strip(),
            download_url=str(data.get("download_url", "")).strip(),
            sha256=str(data.get("sha256", "")).strip().lower(),
            file_size=int(data.get("file_size", 0)),
            mandatory=bool(data.get("mandatory", False)),
            installer_args=list(data.get("installer_args", ["/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"])),
            min_supported_version=str(data.get("min_supported_version", "2026.1.0")).strip(),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "release_date": self.release_date,
            "title": self.title,
            "release_notes": self.release_notes,
            "download_url": self.download_url,
            "sha256": self.sha256,
            "file_size": self.file_size,
            "mandatory": self.mandatory,
            "installer_args": self.installer_args,
            "min_supported_version": self.min_supported_version,
        }


def get_default_download_dir() -> Path:
    """Returns local updates directory (%LOCALAPPDATA%\\Nextructures\\updates)."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        dl_dir = Path(local_app_data) / APP_NAME / "updates"
    else:
        dl_dir = Path.home() / f".{APP_NAME.lower()}" / "updates"
    dl_dir.mkdir(parents=True, exist_ok=True)
    return dl_dir


class UpdateChecker:
    """Handles querying and evaluating remote update manifests."""

    def __init__(self, manifest_url: Optional[str] = None):
        self.manifest_url = manifest_url or get_update_url()

    def check(self, timeout: float = 8.0) -> Tuple[bool, Optional[UpdateManifest], Optional[str]]:
        """
        Queries the remote manifest URL.
        Returns:
            (has_update: bool, manifest: Optional[UpdateManifest], error_message: Optional[str])
        """
        try:
            req = urllib.request.Request(
                self.manifest_url,
                headers={
                    "User-Agent": f"{APP_NAME}/{__version__} (Windows; x64)",
                    "Cache-Control": "no-cache, no-store",
                    "Pragma": "no-cache",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status != 200:
                    return False, None, f"HTTP server returned status {resp.status}"
                data = json.loads(resp.read().decode("utf-8"))
                manifest = UpdateManifest.from_dict(data)

            if not manifest.version:
                return False, None, "Invalid update manifest: missing version"

            has_update = is_newer_version(manifest.version, __version__)
            return has_update, manifest, None

        except urllib.error.URLError as e:
            return False, None, f"Network connection error: {e.reason}"
        except json.JSONDecodeError:
            return False, None, "Invalid manifest: failed to parse JSON"
        except Exception as e:
            return False, None, f"Unexpected update check error: {str(e)}"


class UpdateDownloader:
    """
    Downloads an installer binary with streaming progress callbacks
    and automatic SHA-256 verification.
    """

    def __init__(self, manifest: UpdateManifest, destination_dir: Optional[Path] = None):
        self.manifest = manifest
        self.destination_dir = destination_dir or get_default_download_dir()
        self._is_cancelled = False

    def cancel(self) -> None:
        self._is_cancelled = True

    def download(
        self,
        progress_callback: Optional[Callable[[int, int, float, float], None]] = None,
    ) -> Tuple[bool, Optional[Path], Optional[str]]:
        """
        Executes download.
        progress_callback signature:
            callback(bytes_downloaded: int, total_bytes: int, speed_bps: float, eta_sec: float)
        Returns:
            (success: bool, target_path: Optional[Path], error_message: Optional[str])
        """
        self._is_cancelled = False
        url = self.manifest.download_url
        if not url:
            return False, None, "Download URL is empty"

        # Determine target filename from URL
        filename = url.split("?")[0].split("/")[-1]
        if not filename or not filename.lower().endswith(".exe"):
            filename = f"Nextructures_Setup_v{self.manifest.version}.exe"

        target_path = self.destination_dir / filename
        temp_path = self.destination_dir / f"{filename}.part"

        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": f"{APP_NAME}/{__version__} (Windows; x64)"},
            )

            hasher = hashlib.sha256()
            start_time = time.time()
            bytes_downloaded = 0

            with urllib.request.urlopen(req, timeout=15.0) as resp:
                total_bytes = int(resp.headers.get("Content-Length", self.manifest.file_size or 0))

                with open(temp_path, "wb") as f_out:
                    chunk_size = 64 * 1024  # 64 KB chunks
                    while True:
                        if self._is_cancelled:
                            if temp_path.exists():
                                temp_path.unlink()
                            return False, None, "Download cancelled by user"

                        chunk = resp.read(chunk_size)
                        if not chunk:
                            break

                        f_out.write(chunk)
                        hasher.update(chunk)
                        bytes_downloaded += len(chunk)

                        elapsed = time.time() - start_time
                        speed = bytes_downloaded / elapsed if elapsed > 0 else 0.0
                        eta = (total_bytes - bytes_downloaded) / speed if (speed > 0 and total_bytes > 0) else 0.0

                        if progress_callback:
                            progress_callback(bytes_downloaded, total_bytes, speed, eta)

            # Check SHA-256 integrity
            computed_hash = hasher.hexdigest().lower()
            expected_hash = self.manifest.sha256.lower()

            if expected_hash and computed_hash != expected_hash:
                if temp_path.exists():
                    temp_path.unlink()
                return False, None, f"SHA-256 checksum mismatch! Expected {expected_hash}, got {computed_hash}"

            # Rename temp file to final target
            if target_path.exists():
                try:
                    target_path.unlink()
                except Exception:
                    pass
            temp_path.rename(target_path)

            return True, target_path, None

        except urllib.error.URLError as e:
            if temp_path.exists():
                temp_path.unlink()
            return False, None, f"Network error during download: {e.reason}"
        except Exception as e:
            if temp_path.exists():
                temp_path.unlink()
            return False, None, f"Download error: {str(e)}"


class InstallerRunner:
    """Launches the downloaded installer and handles clean process handoff."""

    @staticmethod
    def launch(
        installer_path: Path,
        silent: bool = True,
        custom_args: Optional[List[str]] = None,
    ) -> Tuple[bool, Optional[str]]:
        """
        Executes setup installer.
        Uses /SILENT /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS for Inno Setup.
        """
        if not installer_path.exists():
            return False, f"Installer not found at {installer_path}"

        args = [str(installer_path)]
        if custom_args is not None:
            args.extend(custom_args)
        elif silent:
            args.extend(["/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"])

        try:
            # On Windows, launch as a completely detached independent process
            creation_flags = 0
            if sys.platform == "win32":
                creation_flags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)

            subprocess.Popen(
                args,
                cwd=str(installer_path.parent),
                creationflags=creation_flags,
                close_fds=True,
            )
            return True, None
        except Exception as e:
            return False, f"Failed to launch installer: {str(e)}"
