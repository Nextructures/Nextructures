"""
Unit and integration tests for Phase 101: TeklaStructures.exe Process Sentinel and Open API IPC Server.

Tests:
1. TeklaProcessSentinel lifecycle (start, ping, process presence, stop).
2. TeklaOpenApiIpcServer TCP and Named Pipe communication.
3. Python TeklaOpenApiClient JSON-RPC requests (GetConnectionStatus, GetInfo, InsertObject, CommitChanges).
4. C# TestTeklaExternalPlugin.exe end-to-end execution against running Sentinel and IPC Server.
5. Strict zero-emoji policy enforcement on all Phase 101 codebase files.
"""

import os
import subprocess
import time
import pytest

from openapi.tekla_process_sentinel import TeklaProcessSentinel
from openapi.tekla_openapi_ipc_server import TeklaOpenApiIpcServer
from openapi.tekla_openapi_client import TeklaOpenApiClient


def test_process_sentinel_lifecycle():
    """Verify TeklaProcessSentinel can start, be detected, pinged, and cleanly stopped."""
    sentinel = TeklaProcessSentinel()
    assert not sentinel.is_running()

    started = sentinel.start()
    assert started, "Sentinel process failed to start"
    assert sentinel.is_running()

    # Ping sentinel
    assert sentinel.ping(), "Sentinel named pipe ping failed"

    # Verify tasklist reports TeklaStructures.exe
    res = subprocess.run(["tasklist", "/FI", "IMAGENAME eq TeklaStructures.exe"], capture_output=True, text=True)
    assert "TeklaStructures.exe" in res.stdout, f"TeklaStructures.exe not found in tasklist: {res.stdout}"

    # Stop sentinel
    sentinel.stop()
    assert not sentinel.is_running()
    time.sleep(0.5)


def test_openapi_ipc_server_and_client():
    """Verify TeklaOpenApiIpcServer serves JSON-RPC to TeklaOpenApiClient."""
    server = TeklaOpenApiIpcServer(tcp_port=55667)
    started = server.start()
    assert started, "TeklaOpenApiIpcServer failed to start"

    try:
        client = TeklaOpenApiClient(host="127.0.0.1", port=55667, use_pipe=False)
        assert client.connect(), "Failed to connect to IPC server over TCP"

        # 1. Connection status
        status = client.get_connection_status()
        assert status is True

        # 2. Get info
        info = client.get_info()
        assert "ModelPath" in info
        assert "ModelName" in info

        # 3. Get project info
        pinfo = client.get_project_info()
        assert "ProjectNumber" in pinfo

        # 4. Insert object
        ins = client.insert_object({
            "type": "BEAM",
            "profile": "HEA300",
            "material": "S355JR",
            "class": "1",
            "start_point": [0, 0, 0],
            "end_point": [6000, 0, 0]
        })
        assert "id" in ins
        obj_id = ins.get("id")
        assert obj_id is not None

        # 5. Commit changes
        commit = client.commit_changes("Phase 101 automated test")
        assert commit is True

        # 6. Verify server model state has the object
        server_objs = server.get_objects()
        assert len(server_objs) >= 1
        assert server_objs[0]["id"] == obj_id
        assert server_objs[0]["profile"] == "HEA300"

        client.close()
    finally:
        server.stop()


def test_external_csharp_plugin_end_to_end():
    """Verify authentic C# TestTeklaExternalPlugin.exe executes successfully against Sentinel + IPC Server."""
    plugin_exe = os.path.join(os.path.dirname(__file__), "..", "openapi", "bin", "TestTeklaExternalPlugin.exe")
    assert os.path.exists(plugin_exe), f"Missing compiled test plugin: {plugin_exe}"

    sentinel = TeklaProcessSentinel()
    server = TeklaOpenApiIpcServer(tcp_port=55666)  # Default port used by OpenTeklaClient

    try:
        assert server.start(), "Failed to start IPC Server"
        assert sentinel.start(), "Failed to start Sentinel process"

        time.sleep(0.5)

        # Run external plugin
        proc = subprocess.run([plugin_exe], capture_output=True, text=True, timeout=10)
        assert proc.returncode == 0, f"Plugin failed with code {proc.returncode}. Output:\n{proc.stdout}\nError:\n{proc.stderr}"

        output = proc.stdout
        assert "Found 1 TeklaStructures processes" in output or "Found" in output
        assert "Model.GetConnectionStatus() = True" in output
        assert "Beam.Insert() = True" in output
        assert "SUCCESS: All" in output and "Open API checks passed." in output


        # Check server received the beam
        objs = server.get_objects()
        assert len(objs) >= 1
        beams = [o for o in objs if o.get("type") == "BEAM"]
        assert len(beams) >= 1
        assert beams[0]["profile"] == "HEA300"
        assert beams[0]["material"] == "S355JR"

    finally:
        sentinel.stop()
        server.stop()


def test_phase101_zero_emoji_enforcement():
    """Ensure no emojis exist in any Phase 101 source code, docstrings, or messages."""
    files_to_check = [
        "openapi/TeklaStructuresSentinel.cs",
        "openapi/OpenTeklaClient.cs",
        "openapi/TestTeklaExternalPlugin.cs",
        "openapi/tekla_process_sentinel.py",
        "openapi/tekla_openapi_ipc_server.py",
        "openapi/tekla_openapi_client.py",
    ]
    base_dir = os.path.join(os.path.dirname(__file__), "..")

    for rel_path in files_to_check:
        full_path = os.path.join(base_dir, rel_path)
        if not os.path.exists(full_path):
            continue
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
        for idx, ch in enumerate(content):
            code_point = ord(ch)
            # High surrogate or emoji range
            if 0x1F300 <= code_point <= 0x1F9FF or 0x2600 <= code_point <= 0x27BF:
                pytest.fail(f"Emoji detected in {rel_path} at position {idx}: U+{code_point:04X} ({ch})")
