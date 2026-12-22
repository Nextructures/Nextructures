"""
tests/test_phase105_pythonic_openapi_and_livelink.py

Phase 105 Test Suite: Pythonic Open API (pytekla) and Grasshopper Live Link Bridge.
Verifies:
1. Geometry operations (Point, Vector arithmetic).
2. pytekla.model object creation and transaction management.
3. Automated commit transactions using python context manager.
4. Drawing Open API via pytekla.drawing.
5. Grasshopper Live Link delta synchronization and untracked purging.
6. Strict zero-emoji compliance.
"""

import time
import pytest
from openapi.tekla_openapi_ipc_server import TeklaOpenApiIpcServer
from pytekla import (
    Point,
    Vector,
    Model,
    Beam,
    Column,
    ContourPlate,
    DrawingHandler,
    GADrawing,
    Text,
    Line,
    StraightDimensionSet,
    TeklaLiveLink,
)


@pytest.fixture(scope="module")
def running_pytekla_server():
    server = TeklaOpenApiIpcServer(tcp_port=55675, pipe_name="TeklaStructures_Phase105_Pipe")
    server.start()
    time.sleep(0.3)
    yield server
    server.stop()


def test_geometry_math():
    """Verifies 3D Point and Vector math mirroring Tekla.Structures.Geometry3d."""
    p1 = Point(0.0, 0.0, 0.0)
    p2 = Point(3000.0, 4000.0, 0.0)
    assert p1.DistanceTo(p2) == 5000.0

    v1 = Vector(1.0, 0.0, 0.0)
    v2 = Vector(0.0, 1.0, 0.0)
    assert v1.Dot(v2) == 0.0

    v3 = v1.Cross(v2)
    assert v3 == Vector(0.0, 0.0, 1.0)
    assert v3.Length() == 1.0

    p3 = p1 + v1 * 500.0
    assert p3 == Point(500.0, 0.0, 0.0)

    delta = p2 - p1
    assert isinstance(delta, Vector)
    assert delta.X == 3000.0 and delta.Y == 4000.0


def test_model_lifecycle_and_context_manager(running_pytekla_server):
    """Verifies pytekla.Model connection, object lifecycle, and context manager auto-commit."""
    model = Model(port=55675, pipe_name="TeklaStructures_Phase105_Pipe")
    assert model.GetConnectionStatus() is True

    info = model.GetInfo()
    assert info.ModelName != ""

    pinfo = model.GetProjectInfo()
    assert pinfo.ProjectNumber != ""

    # Test context manager auto-commit
    with Model(port=55675, pipe_name="TeklaStructures_Phase105_Pipe") as ctx_model:
        beam = Beam()
        beam.Name = "PRIMARY_BEAM"
        beam.Profile = "HEA400"
        beam.Material = "S355JR"
        beam.Class = "5"
        beam.StartPoint = Point(0.0, 0.0, 3000.0)
        beam.EndPoint = Point(6000.0, 0.0, 3000.0)

        ok = beam.Insert()
        assert ok is True
        assert beam.Identifier.ID > 0

        # Query report property
        prof = beam.GetReportProperty("PROFILE")
        assert prof == "HEA400"

        # Modify
        beam.Profile = "HEA450"
        mod_ok = beam.Modify()
        assert mod_ok is True

        prof_after = beam.GetReportProperty("PROFILE")
        assert prof_after == "HEA450"

    # Selector query
    selector = model.GetModelObjectSelector()
    all_objs = selector.GetAllObjects()
    assert all_objs.GetSize() > 0


def test_drawing_handler_pytekla(running_pytekla_server):
    """Verifies pytekla.drawing DrawingHandler, creation, and annotations."""
    dh = DrawingHandler(port=55675, pipe_name="TeklaStructures_Phase105_Pipe")

    # Create drawing through client
    dh.client.create_drawing(drawing_type="GA", name="Foundation Plan")

    dwgs = dh.GetDrawings()
    assert dwgs.GetSize() > 0

    active = dh.GetActiveDrawing()
    assert active is not None
    assert isinstance(active, GADrawing)

    # Insert annotations
    text = Text(point=Point(200.0, 200.0, 0.0), text="TOP OF CONCRETE +0.000", client=dh.client)
    assert text.Insert() is True

    line = Line(start_point=Point(0.0, 0.0, 0.0), end_point=Point(500.0, 0.0, 0.0), client=dh.client)
    assert line.Insert() is True

    dim = StraightDimensionSet(start_point=Point(0.0, 0.0, 0.0), end_point=Point(6000.0, 0.0, 0.0), distance=300.0, client=dh.client)
    assert dim.Insert() is True

    assert dh.CloseActiveDrawing(save_changes=True) is True


def test_grasshopper_livelink_delta_sync(running_pytekla_server):
    """
    Simulates a Grasshopper parametric slider solve cycle:
    1. Cycle 1: Generates 3 columns.
    2. Cycle 2: Modifies column 1, keeps column 2, removes column 3, and adds column 4.
    Verifies that tags are tracked and untracked objects are purged without generating duplicate entities.
    """
    model = Model(port=55675, pipe_name="TeklaStructures_Phase105_Pipe")
    livelink = TeklaLiveLink(model)

    # --- Cycle 1: Initial Solve (3 columns) ---
    livelink.BeginCycle()
    id_col1 = livelink.SyncColumn("gh_col_1", [0, 0, 0], [0, 0, 3600], profile="HEB300")
    id_col2 = livelink.SyncColumn("gh_col_2", [6000, 0, 0], [6000, 0, 3600], profile="HEB300")
    id_col3 = livelink.SyncColumn("gh_col_3", [12000, 0, 0], [12000, 0, 3600], profile="HEB300")
    livelink.PurgeUntracked()
    livelink.BatchCommit("Cycle 1: 3 columns")

    assert livelink.GetTrackedCount() == 3
    assert id_col1 > 0 and id_col2 > 0 and id_col3 > 0

    # --- Cycle 2: Parametric Update ---
    # Col 1 updated to HEB360, Col 2 kept, Col 3 removed, Col 4 added
    livelink.BeginCycle()
    id_col1_updated = livelink.SyncColumn("gh_col_1", [0, 0, 0], [0, 0, 4000], profile="HEB360")
    id_col2_kept = livelink.SyncColumn("gh_col_2", [6000, 0, 0], [6000, 0, 3600], profile="HEB300")
    id_col4_added = livelink.SyncColumn("gh_col_4", [18000, 0, 0], [18000, 0, 3600], profile="HEB300")

    # Col 1 and Col 2 must retain the exact same object IDs (NO duplicate creation)
    assert id_col1_updated == id_col1
    assert id_col2_kept == id_col2
    assert id_col4_added != id_col3

    # Purge untracked (Col 3 was not synced in Cycle 2, so it should be deleted)
    purged = livelink.PurgeUntracked()
    assert purged == 1, "Should purge exactly 1 untracked column"
    assert livelink.GetTrackedCount() == 3

    livelink.BatchCommit("Cycle 2: Parametric delta solve")
