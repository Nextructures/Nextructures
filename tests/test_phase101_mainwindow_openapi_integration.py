"""
tests/test_phase101_mainwindow_openapi_integration.py

Verifies live integration between MainWindow, TeklaOpenApiIpcServer,
TeklaProcessSentinel, and external Open API client calls.

Strict zero-emoji policy enforced.
"""

import os
import pytest
from PySide6.QtWidgets import QApplication

from gui.main_window import MainWindow
from openapi.tekla_openapi_client import TeklaOpenApiClient


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_mainwindow_openapi_server_and_sentinel_startup(qapp):
    """Verify MainWindow automatically starts OpenAPI server & sentinel, and handles insertions."""
    win = MainWindow()
    assert hasattr(win, "openapi_server")
    assert win.openapi_server is not None
    assert win.openapi_server.is_running()

    assert hasattr(win, "openapi_sentinel")
    assert win.openapi_sentinel is not None
    assert win.openapi_sentinel.is_running()

    # Connect client
    client = TeklaOpenApiClient(host="127.0.0.1", port=win.openapi_server.tcp_port, use_pipe=False)
    assert client.connect(), "Failed to connect to MainWindow OpenAPI server"

    try:
        # Check connection status
        assert client.get_connection_status() is True

        # Insert a Beam via Open API
        ins_beam = client.insert_object({
            "type": "BEAM",
            "name": "MAIN_BEAM_B1",
            "profile": "HEA300",
            "material": "S355JR",
            "class": "1",
            "start_point": [0, 0, 0],
            "end_point": [6000, 0, 0]
        })
        beam_id = ins_beam["id"]
        assert beam_id is not None

        # Verify element appears in Viewport3D scene_objects
        found = [obj for obj in win.viewport.scene_objects if obj.get("id") == beam_id]
        assert len(found) == 1
        assert found[0]["profile"] == "HEA300"
        assert found[0]["type"] == "BEAM"

        # Modify Beam profile via Open API
        mod_ok = client.modify_object({
            "id": beam_id,
            "profile": "HEA400",
            "material": "S355J2"
        })
        assert mod_ok is True
        assert found[0]["profile"] == "HEA400"
        assert found[0]["material"] == "S355J2"

        # Commit changes
        assert client.commit_changes("Integrated MainWindow Test") is True

        # Delete Beam via Open API
        del_ok = client.delete_object(beam_id)
        assert del_ok is True
        remaining = [obj for obj in win.viewport.scene_objects if obj.get("id") == beam_id]
        assert len(remaining) == 0

        client.close()
    finally:
        win.close()


def test_mainwindow_openapi_zero_emojis():
    """Ensure no emojis are in the integration test file."""
    test_file = os.path.abspath(__file__)
    with open(test_file, "r", encoding="utf-8") as f:
        content = f.read()
    for idx, ch in enumerate(content):
        code_point = ord(ch)
        if 0x1F300 <= code_point <= 0x1F9FF or 0x2600 <= code_point <= 0x27BF:
            pytest.fail(f"Emoji detected in integration test at position {idx}: U+{code_point:04X} ({ch})")
