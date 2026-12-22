"""
tests/test_phase181_186_direct_manipulation_suite.py

Verification suite for Milestone K (Phases 181 - 186):
Tekla Structures 2022 Direct Manipulation (DM) Suite.
Covers 3D contextual grip handles, live dimension overlays, 3-axis gizmos,
dynamic snapping, contextual mini-toolbar, and headless UI dialog.
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.direct_manipulation_engine import (
    DirectManipulationEngine,
    Vector3,
    PointHandle,
    LineHandle,
    RotationHandle,
    MeasurementGraphic,
    TransformGizmo,
    GizmoAxis,
    SnappingEngine,
    HandleType,
    DragConstraint,
    ContextualMiniToolbar,
)
from gui.dialogs.direct_manipulation_dialog import DirectManipulationDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_phase181_point_and_line_handles_creation():
    """Phase 181: Verifies creation of Start, End, and Midpoint grip handles and centerline."""
    engine = DirectManipulationEngine()
    beam_data = {
        "id": 101,
        "type": "BEAM",
        "start_point": (0.0, 0.0, 3000.0),
        "end_point": (6000.0, 0.0, 3000.0),
        "cx": 3000.0,
        "cy": 0.0,
        "cz": 3000.0,
        "dx": 6000.0,
    }
    engine.build_handles_for_part(beam_data)

    assert len(engine.handles) == 3
    h_start = next(h for h in engine.handles if h.handle_type == HandleType.START)
    h_end = next(h for h in engine.handles if h.handle_type == HandleType.END)
    h_mid = next(h for h in engine.handles if h.handle_type == HandleType.MIDPOINT)

    assert h_start.position.x == 0.0 and h_start.position.z == 3000.0
    assert h_end.position.x == 6000.0 and h_end.position.z == 3000.0
    assert h_mid.position.x == 3000.0 and h_mid.position.z == 3000.0

    assert len(engine.line_handles) == 1
    assert engine.line_handles[0].length() == 6000.0


def test_phase182_live_dimension_inline_parser():
    """Phase 182: Verifies dynamic measurement display and inline arithmetic parsing (+/-)."""
    p1 = Vector3(0.0, 0.0, 0.0)
    p2 = Vector3(4500.0, 0.0, 0.0)
    meas = MeasurementGraphic(start=p1, end=p2)

    assert meas.get_dimension_value() == 4500.0
    assert "4500.0" in meas.get_display_text()

    # Exact value change
    v_exact = meas.parse_inline_input("6000")
    assert v_exact == 6000.0

    # Relative positive addition
    v_add = meas.parse_inline_input("+500")
    assert v_add == 5000.0

    # Relative subtraction
    v_sub = meas.parse_inline_input("-1500")
    assert v_sub == 3000.0

    # Invalid input handling
    assert meas.parse_inline_input("abc") is None


def test_phase183_transform_gizmo_and_axis_constraints():
    """Phase 183: Verifies 3-axis transform gizmo color mappings and translation constraints."""
    gizmo = TransformGizmo(origin=Vector3(100.0, 200.0, 300.0))
    colors = gizmo.get_axis_colors()

    assert colors[GizmoAxis.X] == "#FF3333"  # Red
    assert colors[GizmoAxis.Y] == "#33FF33"  # Green
    assert colors[GizmoAxis.Z] == "#3388FF"  # Blue

    mouse_delta = Vector3(50.0, 75.0, 100.0)

    # Axial translation
    tx = gizmo.compute_translation(GizmoAxis.X, mouse_delta)
    assert tx.x == 50.0 and tx.y == 0.0 and tx.z == 0.0

    tz = gizmo.compute_translation(GizmoAxis.Z, mouse_delta)
    assert tz.x == 0.0 and tz.y == 0.0 and tz.z == 100.0

    # Planar translation
    t_xy = gizmo.compute_translation(GizmoAxis.XY, mouse_delta)
    assert t_xy.x == 50.0 and t_xy.y == 75.0 and t_xy.z == 0.0


def test_phase184_dynamic_snapping_point_and_angles():
    """Phase 184: Verifies point tolerance snapping and 45/90-degree angular snap bands."""
    snapping = SnappingEngine(snap_tolerance=30.0)

    refs = [Vector3(0.0, 0.0, 0.0), Vector3(1000.0, 0.0, 0.0), Vector3(2000.0, 1000.0, 0.0)]

    # Point snapping within tolerance
    pt_near = Vector3(1015.0, 10.0, 5.0)
    snapped_pt, is_snapped = snapping.snap_to_point(pt_near, refs)
    assert is_snapped is True
    assert snapped_pt == Vector3(1000.0, 0.0, 0.0)

    # Point beyond tolerance
    pt_far = Vector3(1050.0, 50.0, 0.0)
    _, is_snapped_far = snapping.snap_to_point(pt_far, refs)
    assert is_snapped_far is False

    # Angular snapping: 88.5 degrees snaps to 90 degrees
    base = Vector3(0.0, 0.0, 0.0)
    candidate = Vector3(2.6, 99.9, 0.0)  # ~88.5 deg
    snapped_ang_pt, target_deg = snapping.snap_to_angle(base, candidate)
    assert target_deg == 90.0
    assert abs(snapped_ang_pt.x) < 1e-4
    assert round(snapped_ang_pt.y) == 100.0


def test_phase185_constrained_handle_dragging_and_geometry_update():
    """Phase 185: Verifies dragging handles along member axis and inline length update."""
    engine = DirectManipulationEngine()
    beam = {
        "id": 202,
        "type": "BEAM",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (4000.0, 0.0, 0.0),
        "cx": 2000.0,
        "cy": 0.0,
        "cz": 0.0,
        "dx": 4000.0,
    }
    engine.build_handles_for_part(beam)

    # Drag end handle by +1000mm in X (with Y and Z mouse noise)
    raw_delta = Vector3(1000.0, 250.0, -150.0)
    eff_delta = engine.drag_handle("part_202_end", raw_delta)

    # Axial projection: only X component is applied
    assert eff_delta.x == 1000.0
    assert eff_delta.y == 0.0
    assert eff_delta.z == 0.0

    # Inline length application to 7500mm
    engine.apply_length_input(beam, 7500.0, from_start=False)
    assert beam["start_point"] == (0.0, 0.0, 0.0)
    assert beam["end_point"] == (7500.0, 0.0, 0.0)
    assert beam["dx"] == 7500.0
    assert beam["cx"] == 3750.0


def test_phase186_contextual_mini_toolbar_and_dialog_headless(qapp):
    """Phase 186: Verifies contextual toolbar action routing and headless dialog execution."""
    engine = DirectManipulationEngine()
    beam = {
        "id": 303,
        "type": "BEAM",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (5000.0, 0.0, 0.0),
        "cx": 2500.0,
        "cy": 0.0,
        "cz": 0.0,
        "dx": 5000.0,
    }
    engine.build_handles_for_part(beam)

    # Mini-toolbar action routing
    cb = engine.mini_toolbar.trigger_action("ROTATE_90")
    assert cb == "on_rotate_90"

    # Headless Dialog instantiation
    dlg = DirectManipulationDialog(dm_engine=engine)
    assert dlg.tabs.count() == 5
    assert dlg.tbl_handles.rowCount() == 3

    # Apply dimension signal test
    received_dims = []
    dlg.dimension_applied.connect(lambda d: received_dims.append(d))
    dlg.txt_inline_dim.setText("8200")
    dlg.btn_apply_dim.click()
    assert len(received_dims) == 1
    assert received_dims[0] == 8200.0


def test_zero_emojis_in_source():
    """Enforces zero emojis in Milestone K source files."""
    files_to_check = [
        os.path.join(os.path.dirname(__file__), "..", "core", "direct_manipulation_engine.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "dialogs", "direct_manipulation_dialog.py"),
        os.path.abspath(__file__),
    ]
    for file_path in files_to_check:
        with open(file_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {os.path.basename(file_path)} line {line_no}: {ch!r} (U+{code:04X})"
                    )
