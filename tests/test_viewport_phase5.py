"""
tests/test_viewport_phase5.py

Unit tests for Phase 5 Tekla Modeling Mechanics & Inquire Diagnostics Parity:
1. Copy Special Linear (multi-copy duplication with dX, dY, dZ vector)
2. Move Special Linear (spatial translation of coordinates, bounds, and faces)
3. CopyMoveLinearDialog (values parsing, mode handling, vector setters)
4. Tekla Inquire Object Dialog (Shift+I report generation, weight, geometry)
5. Direct Numeric Distance Entry (typing 6000 + Enter creates exact member length)
6. Construction Lines & Points with SnapEngine integration
"""

import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QMouseEvent, QKeyEvent


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_copy_linear(qapp):
    """Verifies that copy_linear duplicates selected element N times along translation vector."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {
            "id": 1, "name": "COL C1", "type": "COLUMN", "profile": "W12X58",
            "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0,
            "start_point": (0.0, 0.0, 0.0), "end_point": (0.0, 0.0, 4000.0), "visible": True
        }
    ]
    vp.selected_object_id = 1
    vp.selected_object_ids = [1]

    # Duplicate 3 times along X by 6000 mm
    new_ids = vp.copy_linear(dx=6000.0, dy=0.0, dz=0.0, copies=3)

    assert len(new_ids) == 3
    assert len(vp.scene_objects) == 4

    copy1 = next(o for o in vp.scene_objects if o["id"] == new_ids[0])
    copy2 = next(o for o in vp.scene_objects if o["id"] == new_ids[1])
    copy3 = next(o for o in vp.scene_objects if o["id"] == new_ids[2])

    assert copy1["cx"] == 6000.0
    assert copy1["start_point"] == (6000.0, 0.0, 0.0)
    assert copy1["end_point"] == (6000.0, 0.0, 4000.0)

    assert copy2["cx"] == 12000.0
    assert copy3["cx"] == 18000.0


def test_move_linear(qapp):
    """Verifies that move_linear translates selected element coordinates and vertices."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {
            "id": 10, "name": "BEAM B1", "type": "BEAM", "profile": "W14X82",
            "cx": 3000.0, "cy": 0.0, "cz": 4000.0, "dx": 6000.0, "dy": 200.0, "dz": 300.0,
            "start_point": (0.0, 0.0, 4000.0), "end_point": (6000.0, 0.0, 4000.0),
            "faces_3d": [[(0.0, 0.0, 4000.0), (6000.0, 0.0, 4000.0), (6000.0, 200.0, 4000.0)]],
            "visible": True
        }
    ]
    vp.selected_object_id = 10
    vp.selected_object_ids = [10]

    vp.move_linear(dx=1000.0, dy=-500.0, dz=1500.0)

    moved = vp.scene_objects[0]
    assert moved["cx"] == 4000.0
    assert moved["cy"] == -500.0
    assert moved["cz"] == 5500.0
    assert moved["start_point"] == (1000.0, -500.0, 5500.0)
    assert moved["end_point"] == (7000.0, -500.0, 5500.0)
    assert moved["faces_3d"][0][0] == (1000.0, -500.0, 5500.0)


def test_copy_move_linear_dialog(qapp):
    """Verifies CopyMoveLinearDialog input validation, vector setters, and copies logic."""
    from gui.dialogs.copy_move_linear_dialog import CopyMoveLinearDialog

    # 1. COPY mode
    dlg_copy = CopyMoveLinearDialog(mode="COPY")
    dlg_copy.set_vector(4500.0, 1500.0, -250.0)
    dlg_copy.spin_copies.setValue(4)
    dx, dy, dz, copies = dlg_copy.get_values()
    assert dx == 4500.0
    assert dy == 1500.0
    assert dz == -250.0
    assert copies == 4

    # 2. MOVE mode (copies fixed to 1)
    dlg_move = CopyMoveLinearDialog(mode="MOVE")
    assert not dlg_move.spin_copies.isEnabled()
    dlg_move.set_vector(100.0, 200.0, 300.0)
    dx_m, dy_m, dz_m, copies_m = dlg_move.get_values()
    assert dx_m == 100.0
    assert dy_m == 200.0
    assert dz_m == 300.0
    assert copies_m == 1


def test_inquire_object_dialog(qapp):
    """Verifies Tekla Inquire report formatting with accurate geometric and section diagnostics."""
    from gui.dialogs.inquire_object_dialog import InquireObjectDialog

    obj_sample = {
        "id": 42,
        "name": "MAIN GIRDER MG1",
        "type": "BEAM",
        "profile": "W24X104",
        "material": "S355JR",
        "class": "2",
        "phase": "Phase 1 - Superstructure",
        "cx": 4000.0,
        "cy": 2000.0,
        "cz": 4000.0,
        "dx": 8000.0,
        "dy": 300.0,
        "dz": 600.0,
        "length": 8000.0,
        "start_point": (0.0, 2000.0, 4000.0),
        "end_point": (8000.0, 2000.0, 4000.0),
    }

    dlg = InquireObjectDialog(obj_sample)
    report_text = dlg.txt_report.toPlainText()

    assert "TEKLA STRUCTURES INQUIRE OBJECT REPORT" in report_text
    assert "MAIN GIRDER MG1" in report_text
    assert "W24X104" in report_text
    assert "S355JR" in report_text
    assert "8000.0 mm" in report_text
    assert "Estimated Weight" in report_text
    assert "Center of Gravity" in report_text
    assert "Phase 1 - Superstructure" in report_text


def test_direct_numeric_distance_entry(qapp):
    """Verifies that typing numeric distance (e.g. 6000 + Enter) creates beam at exact length."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = []

    # Activate CREATE_BEAM and set first point
    vp.set_tool("CREATE_BEAM")
    vp.beam_start_point = (0.0, 0.0, 4000.0)
    vp._current_mouse_pos = QPointF(vp.width() / 2.0 + 100.0, vp.height() / 2.0)

    # Type '6', '0', '0', '0'
    for ch in "6000":
        ev = QKeyEvent(QKeyEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, ch)
        vp.keyPressEvent(ev)

    assert vp._numeric_input_buffer == "6000"

    # Test Backspace
    ev_back = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Backspace, Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_back)
    assert vp._numeric_input_buffer == "600"

    # Type '0' back
    ev_zero = QKeyEvent(QKeyEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, "0")
    vp.keyPressEvent(ev_zero)
    assert vp._numeric_input_buffer == "6000"

    # Press Enter to finalize placement
    ev_enter = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(ev_enter)

    assert vp.active_tool == "SELECT"
    assert vp._numeric_input_buffer == ""
    assert len(vp.scene_objects) == 1

    created_beam = vp.scene_objects[0]
    assert created_beam["type"] == "BEAM"
    sp = created_beam["start_point"]
    ep = created_beam["end_point"]
    beam_length = math.dist(sp, ep)
    assert pytest.approx(beam_length, abs=1.0) == 6000.0


def test_construction_lines_and_snaps(qapp):
    """Verifies construction line and point creation and SnapEngine snap point detection."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = []

    # 1. Create construction line
    vp.set_tool("CREATE_CONSTRUCTION_LINE")
    # Simulate clicking start at (0, 0, 0) and end at (6000, 0, 0)
    vp._construction_start_point = (0.0, 0.0, 0.0)

    pt2_screen = vp._project_3d_to_2d(6000.0, 0.0, 0.0)
    center_x = vp.width() / 2.0 + vp.camera_pan_x
    center_y = vp.height() / 2.0 + vp.camera_pan_y
    pos2 = QPointF(pt2_screen.x() * vp.zoom_factor + center_x, pt2_screen.y() * vp.zoom_factor + center_y)
    ev = QMouseEvent(QMouseEvent.Type.MouseButtonPress, pos2, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    vp.mousePressEvent(ev)

    assert len(vp.construction_lines) == 1
    assert vp.construction_lines[0]["p1"] == (0.0, 0.0, 0.0)
    assert vp.construction_lines[0]["p2"] == (6000.0, 0.0, 0.0)

    # 2. Check SnapEngine detects endpoints and midpoint of construction line
    snaps = vp.snap_engine.get_snap_points(vp.scene_objects, vp.construction_lines, vp.construction_points)
    const_snaps = [s for s in snaps if "Const" in s.label]
    assert len(const_snaps) >= 3  # 2 endpoints + 1 midpoint

    # 3. Create construction points (divide span)
    vp.set_tool("CREATE_CONSTRUCTION_POINTS")
    vp._construction_start_point = (0.0, 0.0, 0.0)
    pt_div_screen = vp._project_3d_to_2d(4000.0, 0.0, 0.0)
    pos_div = QPointF(pt_div_screen.x() * vp.zoom_factor + center_x, pt_div_screen.y() * vp.zoom_factor + center_y)
    ev_div = QMouseEvent(QMouseEvent.Type.MouseButtonPress, pos_div, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    vp.mousePressEvent(ev_div)

    assert len(vp.construction_points) == 5  # 0%, 25%, 50%, 75%, 100%
    snaps2 = vp.snap_engine.get_snap_points(vp.scene_objects, vp.construction_lines, vp.construction_points)
    point_snaps = [s for s in snaps2 if s.label == "Const Point"]
    assert len(point_snaps) == 5
