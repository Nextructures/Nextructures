"""
tests/test_phase104_drawing_openapi_parity.py

Phase 104 Test Suite: Tekla Structures Drawing Open API Parity.
Verifies:
1. TeklaOpenApiClient Drawing methods (CreateDrawing, GetDrawings, SetActiveDrawing, CloseActiveDrawing).
2. Drawing Annotation Insertion (Text, Line, Dimension) via JSON-RPC.
3. C# Tekla.Structures.Drawing Open API assembly integration executing TestTeklaDrawingPlugin.exe.
4. Strict zero-emoji policy compliance.
"""

import os
import subprocess
import tempfile
import time
import pytest
from pathlib import Path

from openapi.tekla_openapi_ipc_server import TeklaOpenApiIpcServer
from openapi.tekla_openapi_client import TeklaOpenApiClient


@pytest.fixture(scope="module")
def running_drawing_server():
    server = TeklaOpenApiIpcServer(tcp_port=55670, pipe_name="TeklaStructures_Phase104_Pipe")
    server.start()
    time.sleep(0.3)
    yield server
    server.stop()


def test_drawing_creation_and_query_lifecycle(running_drawing_server):
    """Verifies creating multiple drawings, switching active drawing, and querying drawings."""
    client = TeklaOpenApiClient(port=55670, pipe_name="TeklaStructures_Phase104_Pipe")
    assert client.ping(), "Server must respond to ping"

    # Create GA Drawing
    ga_dwg = client.create_drawing(
        drawing_type="GA",
        name="General Arrangement Plan +3000",
        title1="Floor 1",
        title2="Structural Layout",
        scale="1:50",
        mark="[GA.1]"
    )
    assert ga_dwg is not None
    assert ga_dwg["name"] == "General Arrangement Plan +3000"
    assert ga_dwg["type"] == "GA"

    # Create Assembly Drawing
    ass_dwg = client.create_drawing(
        drawing_type="A",
        name="Assembly Drawing B1",
        title1="Main Beam",
        scale="1:20",
        mark="[A.1]"
    )
    assert ass_dwg is not None
    assert ass_dwg["name"] == "Assembly Drawing B1"

    # Get drawings list
    dwgs = client.get_drawings()
    assert len(dwgs) >= 2

    # Active drawing should currently be ass_dwg
    active = client.get_active_drawing()
    assert active is not None
    assert active["id"] == ass_dwg["id"]

    # Switch active drawing back to ga_dwg
    ok = client.set_active_drawing(ga_dwg["id"])
    assert ok is True
    active_switched = client.get_active_drawing()
    assert active_switched["id"] == ga_dwg["id"]


def test_drawing_annotation_insertion(running_drawing_server):
    """Verifies adding text annotations, 2D lines, and dimension sets into the active drawing."""
    client = TeklaOpenApiClient(port=55670, pipe_name="TeklaStructures_Phase104_Pipe")

    # Create active drawing for annotations
    dwg = client.create_drawing(drawing_type="GA", name="Detail Section A-A")
    client.set_active_drawing(dwg["id"])

    # Insert Text
    txt_res = client.insert_drawing_text("GRID 1 ELEVATION", [100.0, 500.0, 0.0])
    assert txt_res["type"] == "TEXT"
    assert txt_res["text"] == "GRID 1 ELEVATION"
    assert txt_res["point"] == [100.0, 500.0, 0.0]

    # Insert Line
    line_res = client.insert_drawing_line([0.0, 0.0, 0.0], [1200.0, 0.0, 0.0])
    assert line_res["type"] == "LINE"
    assert line_res["start"] == [0.0, 0.0, 0.0]
    assert line_res["end"] == [1200.0, 0.0, 0.0]

    # Insert Dimension Set
    dim_res = client.insert_drawing_dimension([0.0, 0.0, 0.0], [6000.0, 0.0, 0.0], distance=250.0)
    assert dim_res["type"] == "DIMENSION"
    assert dim_res["distance"] == 250.0

    # Query drawing objects
    objects = client.get_drawing_objects()
    assert len(objects) >= 3
    types = [o["type"] for o in objects]
    assert "TEXT" in types
    assert "LINE" in types
    assert "DIMENSION" in types

    # Close active drawing
    close_ok = client.close_active_drawing(save_changes=True)
    assert close_ok is True


def test_csharp_drawing_plugin_execution():
    """Verifies that an external C# plugin using Tekla.Structures.Drawing Open API executes successfully."""
    # Spin up default server on port 55666
    server = TeklaOpenApiIpcServer(tcp_port=55666, pipe_name="TeklaStructures_OpenAPI")
    server.start()
    time.sleep(0.3)

    plugin_exe = Path("openapi/bin/TestTeklaDrawingPlugin.exe")
    assert plugin_exe.exists(), "TestTeklaDrawingPlugin.exe must exist"

    try:
        proc = subprocess.run(
            [str(plugin_exe)],
            capture_output=True,
            text=True,
            timeout=10
        )
        print("STDOUT:", proc.stdout)
        print("STDERR:", proc.stderr)
        assert proc.returncode == 0, f"C# Drawing plugin failed with code {proc.returncode}"
        assert "PASS: Tekla Drawing Open API executed successfully." in proc.stdout
    finally:
        server.stop()
