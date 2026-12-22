"""
tests/test_updater.py

Unit and Integration Tests for Nextructures 2026 Versioning & Auto-Updater Engine.
"""

import os
import sys
import json
import time
import hashlib
import tempfile
import threading
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler

import pytest

from core.version import (
    APP_NAME,
    APP_EDITION,
    __version__,
    DISPLAY_VERSION,
    get_update_url,
    is_newer_version,
    get_version_info,
)
from core.updater import (
    UpdateManifest,
    UpdateChecker,
    UpdateDownloader,
    InstallerRunner,
    get_default_download_dir,
)


def test_version_helpers():
    """Validates semantic version comparison rules for Nextructures 2026."""
    assert is_newer_version("2026.1.1", "2026.1.0") is True
    assert is_newer_version("2026.2.0", "2026.1.0") is True
    assert is_newer_version("2027.0.0", "2026.1.0") is True
    assert is_newer_version("2026.1.0", "2026.1.0") is False
    assert is_newer_version("2026.0.9", "2026.1.0") is False
    assert is_newer_version("2025.4.0", "2026.1.0") is False
    assert is_newer_version("", "2026.1.0") is False


def test_version_info_metadata():
    """Validates application version dictionary contents."""
    info = get_version_info()
    assert info["app_name"] == "Nextructures"
    assert info["app_edition"] == "2026"
    assert info["version"] == "2026.1.0"
    assert "gridmotion-dfc.com" in info["default_domain"]


def test_dynamic_update_url_env_override(monkeypatch):
    """Validates dynamic update URL override via NEXTRUCTURES_UPDATE_URL environment variable."""
    custom_url = "https://custom.repo.internal/updates/latest.json"
    monkeypatch.setenv("NEXTRUCTURES_UPDATE_URL", custom_url)
    assert get_update_url() == custom_url

    monkeypatch.delenv("NEXTRUCTURES_UPDATE_URL", raising=False)
    assert "latest.json" in get_update_url()


def test_manifest_serialization():
    """Validates UpdateManifest dataclass serialization and parsing."""
    raw = {
        "version": "2026.2.0",
        "release_date": "2026-10-01",
        "title": "Nextructures 2026 Feature Release",
        "release_notes": "- New automated connection solver\n- Performance updates",
        "download_url": "https://github.com/Nextructures/Nextructures/releases/download/v2027.7.0/Nextructures_2027_V7.0_Setup.exe",
        "sha256": "abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
        "file_size": 1048576,
        "mandatory": False,
        "installer_args": ["/SILENT"],
        "min_supported_version": "2026.1.0",
    }
    manifest = UpdateManifest.from_dict(raw)
    assert manifest.version == "2026.2.0"
    assert manifest.file_size == 1048576
    assert manifest.mandatory is False

    d = manifest.to_dict()
    assert d["version"] == "2026.2.0"
    assert d["download_url"] == raw["download_url"]


def test_mock_http_server_update_check_and_download():
    """
    Spawns an in-process ephemeral HTTP server to test end-to-end
    update checking, chunked downloading, and SHA-256 integrity verification.
    """
    with tempfile.TemporaryDirectory() as srv_dir:
        srv_path = Path(srv_dir)

        # 1. Create mock payload file
        mock_payload_content = b"Nextructures 2026 Test Installer Binary Content -- " * 200
        hasher = hashlib.sha256(mock_payload_content)
        mock_hash = hasher.hexdigest().lower()

        payload_name = "Nextructures_2026_Setup.exe"
        (srv_path / payload_name).write_bytes(mock_payload_content)

        # 2. Host mock server on an ephemeral random port
        class QuietHandler(SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=srv_dir, **kwargs)

            def log_message(self, format, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), QuietHandler)
        port = server.server_address[1]
        srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
        srv_thread.start()

        try:
            # 3. Write mock latest.json
            manifest_dict = {
                "version": "2026.2.0",
                "release_date": "2026-09-12",
                "title": "Nextructures 2026 Next Update",
                "release_notes": "- Verified Automated Download",
                "download_url": f"http://127.0.0.1:{port}/{payload_name}",
                "sha256": mock_hash,
                "file_size": len(mock_payload_content),
                "mandatory": False,
            }
            (srv_path / "latest.json").write_text(json.dumps(manifest_dict), encoding="utf-8")

            # 4. Test UpdateChecker
            checker = UpdateChecker(manifest_url=f"http://127.0.0.1:{port}/latest.json")
            has_update, manifest, err = checker.check()
            assert err is None
            assert has_update is True
            assert manifest is not None
            assert manifest.version == "2026.2.0"

            # 5. Test UpdateDownloader with progress callback
            with tempfile.TemporaryDirectory() as dl_dir:
                dl_path = Path(dl_dir)
                downloader = UpdateDownloader(manifest, destination_dir=dl_path)

                progress_records = []
                def on_progress(bytes_dl, total, speed, eta):
                    progress_records.append((bytes_dl, total))

                ok, target_file, err = downloader.download(progress_callback=on_progress)
                assert ok is True
                assert err is None
                assert target_file is not None
                assert target_file.exists()
                assert target_file.read_bytes() == mock_payload_content
                assert len(progress_records) > 0

                # 6. Test SHA-256 mismatch detection
                manifest.sha256 = "0000000000000000000000000000000000000000000000000000000000000000"
                corrupted_downloader = UpdateDownloader(manifest, destination_dir=dl_path)
                ok, target_file, err = corrupted_downloader.download()
                assert ok is False
                assert "mismatch" in err.lower()

        finally:
            server.shutdown()
            server.server_close()


def test_installer_runner_validation():
    """Validates InstallerRunner error handling for missing files."""
    fake_path = Path("C:/NonExistent/Nextructures_Setup.exe")
    ok, err = InstallerRunner.launch(fake_path)
    assert ok is False
    assert "not found" in err.lower()
