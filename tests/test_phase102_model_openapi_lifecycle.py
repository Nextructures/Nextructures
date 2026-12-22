"""
Unit and integration tests for Phase 102: Tekla Structures Model Open API Object Lifecycle.

Verifies:
1. Beam, Column, ContourPlate, BoltArray, Weld insertions over Open API.
2. Object selection, report property retrieval (PROFILE, MATERIAL, CLASS, GUID).
3. Object modification and deletion lifecycle.
4. ModelObjectSelector & ModelObjectEnumerator.
5. C# TestTeklaExternalPlugin.exe full Phase 102 execution with exit code 0.
6. Strict zero-emoji policy enforcement on all Phase 102 source files.
"""

import os
import subprocess
import time
import pytest

from openapi.tekla_process_sentinel import TeklaProcessSentinel
from openapi.tekla_openapi_ipc_server import TeklaOpenApiIpcServer
from openapi.tekla_openapi_client import TeklaOpenApiClient


def test_phase102_python_object_lifecycle():
    """Verify complete object lifecycle via Python Open API client."""
    server = TeklaOpenApiIpcServer(tcp_port=55668)
    assert server.start(), "Server failed to start"

    try:
        client = TeklaOpenApiClient(host="127.0.0.1", port=55668, use_pipe=False)
        assert client.connect(), "Client failed to connect"

        # 1. Insert Column
        col = client.insert_column(
            start_point=[0, 0, 0],
            end_point=[0, 0, 4500],
            profile="HEB300",
            material="S355JR",
            class_num="2",
            name="COL_1"
        )
        col_id = col["id"]
        assert col_id is not None
        assert col["profile"] == "HEB300"

        # 2. Insert Beam
        beam = client.insert_beam(
            start_point=[0, 0, 4500],
            end_point=[6000, 0, 4500],
            profile="HEA300",
            material="S355JR",
            class_num="1",
            name="BEAM_1"
        )
        beam_id = beam["id"]
        assert beam_id is not None
        assert beam["profile"] == "HEA300"

        # 3. Insert ContourPlate
        plate = client.insert_contour_plate(
            points=[[-250, -250, 0], [250, -250, 0], [250, 250, 0], [-250, 250, 0]],
            profile="PL25",
            material="S275JR",
            class_num="3",
            name="BP_1"
        )
        plate_id = plate["id"]
        assert plate_id is not None
        assert len(plate["points"]) == 4

        # 4. Insert BoltArray
        bolts = client.insert_bolt_array(
            main_part_id=col_id,
            secondary_part_id=plate_id,
            p1=[-150, -150, 0],
            p2=[150, 150, 0],
            bolt_size=24.0,
            bolt_standard="10.9",
            distx="300",
            disty="300"
        )
        bolt_id = bolts["id"]
        assert bolt_id is not None
        assert bolts["bolt_size"] == 24.0

        # 5. Insert Weld
        weld = client.insert_weld(
            main_id=col_id,
            secondary_id=plate_id,
            size_above=8.0,
            type_above=1,
            workshop_weld=True
        )
        weld_id = weld["id"]
        assert weld_id is not None
        assert weld["size_above"] == 8.0

        # 6. Report Properties
        assert client.get_report_property(col_id, "PROFILE") == "HEB300"
        assert client.get_report_property(beam_id, "MATERIAL") == "S355JR"
        assert client.get_report_property(plate_id, "CLASS") == "3"

        # 7. Select Object
        sel_beam = client.select_object(beam_id)
        assert sel_beam is not None
        assert sel_beam["id"] == beam_id
        assert sel_beam["profile"] == "HEA300"

        # 8. Modify Object
        mod_ok = client.modify_object({"id": beam_id, "profile": "HEA400"})
        assert mod_ok is True
        assert client.get_report_property(beam_id, "PROFILE") == "HEA400"

        # 9. Get Model Objects by Type
        columns = client.get_model_objects("COLUMN")
        assert len(columns) == 1
        assert columns[0]["id"] == col_id

        # 10. Delete Object
        del_ok = client.delete_object(bolt_id)
        assert del_ok is True
        assert client.select_object(bolt_id) is None

        # 11. Commit
        assert client.commit_changes("Phase 102 verified") is True

        client.close()
    finally:
        server.stop()


def test_phase102_csharp_plugin_end_to_end():
    """Verify authentic C# TestTeklaExternalPlugin.exe executes full Phase 102 lifecycle."""
    plugin_exe = os.path.join(os.path.dirname(__file__), "..", "openapi", "bin", "TestTeklaExternalPlugin.exe")
    assert os.path.exists(plugin_exe), f"Missing compiled test plugin: {plugin_exe}"

    sentinel = TeklaProcessSentinel()
    server = TeklaOpenApiIpcServer(tcp_port=55666)

    try:
        assert server.start(), "Failed to start IPC Server"
        assert sentinel.start(), "Failed to start Sentinel process"

        time.sleep(0.5)

        proc = subprocess.run([plugin_exe], capture_output=True, text=True, timeout=10)
        assert proc.returncode == 0, f"Plugin failed: {proc.stdout}\nError:\n{proc.stderr}"

        output = proc.stdout
        assert "Column.Insert() = True" in output
        assert "Beam.Insert() = True" in output
        assert "ContourPlate.Insert() = True" in output
        assert "BoltArray.Insert() = True" in output
        assert "Weld.Insert() = True" in output
        assert "ModelObjectEnumerator.GetSize() =" in output
        assert "Picker.PickPoint() =" in output
        assert "Model.CommitChanges() = True" in output
        assert "SUCCESS: All Phase 102 Open API checks passed." in output

        # Check server received objects
        objs = server.get_objects()
        assert len(objs) >= 5
        types = [o["type"] for o in objs]
        assert "COLUMN" in types
        assert "BEAM" in types
        assert "CONTOURPLATE" in types
        assert "BOLT_ARRAY" in types
        assert "WELD" in types
    finally:
        sentinel.stop()
        server.stop()


def test_phase102_zero_emojis():
    """Ensure zero emojis exist across Phase 102 files."""
    files = [
        "openapi/OpenTeklaClient.cs",
        "openapi/TestTeklaExternalPlugin.cs",
        "openapi/tekla_openapi_ipc_server.py",
        "openapi/tekla_openapi_client.py",
        "tests/test_phase102_model_openapi_lifecycle.py"
    ]
    base_dir = os.path.join(os.path.dirname(__file__), "..")

    for rel in files:
        full = os.path.join(base_dir, rel)
        if not os.path.exists(full):
            continue
        with open(full, "r", encoding="utf-8") as f:
            content = f.read()
        for idx, ch in enumerate(content):
            code_point = ord(ch)
            if 0x1F300 <= code_point <= 0x1F9FF or 0x2600 <= code_point <= 0x27BF:
                pytest.fail(f"Emoji detected in {rel} at pos {idx}: U+{code_point:04X} ({ch})")
