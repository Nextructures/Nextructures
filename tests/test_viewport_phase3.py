"""
tests/test_viewport_phase3.py

Unit tests for Phase 3 Advanced Tekla Viewport Features:
1. Selection Filter Engine & Dialog (Ctrl+G Parity)
2. Work Plane Quick Switcher
3. Tab Key Snap Point Cycling
4. Keyboard View Rotation (Ctrl+Arrows)
5. Direct Element Drag & Move
"""

import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_selection_filter_engine(qapp):
    """Verifies that SelectionFilter rules accurately match and filter parts with wildcards."""
    from core.selection_filter import SelectionFilter, SelectionFilterRule

    col = {"id": 1, "type": "COLUMN", "profile": "W14X82", "material": "A992", "class": "1"}
    beam = {"id": 2, "type": "BEAM", "profile": "HEA300", "material": "S355JR", "class": "2"}
    plate = {"id": 3, "type": "PLATE", "profile": "PL20", "material": "A36", "class": "3"}

    # Rule 1: Wildcard W* profile
    rule_w = SelectionFilterRule("Part", "Profile", "Equals", "W*")
    assert rule_w.matches(col) is True
    assert rule_w.matches(beam) is False
    assert rule_w.matches(plate) is False

    # Rule 2: Contains HEA
    rule_hea = SelectionFilterRule("Part", "Profile", "Contains", "HEA")
    assert rule_hea.matches(beam) is True
    assert rule_hea.matches(col) is False

    # Filter: Beams Only preset
    flt_beams = SelectionFilter.beams_only()
    assert flt_beams.passes(beam) is True
    assert flt_beams.passes(col) is False


def test_selection_filter_integration_in_viewport(qapp):
    """Verifies that Viewport3D box selection respects active SelectionFilter."""
    from gui.viewport_3d import Viewport3D
    from core.selection_filter import SelectionFilter

    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {"id": 10, "name": "C1", "type": "COLUMN", "profile": "W14X82", "cx": 0, "cy": 0, "cz": 0, "dx": 300, "dy": 300, "dz": 4000, "visible": True},
        {"id": 20, "name": "B1", "type": "BEAM", "profile": "HEA300", "cx": 0, "cy": 0, "cz": 0, "dx": 300, "dy": 300, "dz": 4000, "visible": True},
    ]

    # Activate Beams Only filter
    vp.selection_filter = SelectionFilter.beams_only()

    # Box select enclosing both
    vp._finish_box_select(QPointF(0, 0), QPointF(800, 600))
    # Only B1 should be selected
    assert 20 in vp.selected_object_ids
    assert 10 not in vp.selected_object_ids


def test_tab_snap_cycling(qapp):
    """Verifies that pressing Tab cycles through candidate snap points."""
    from gui.viewport_3d import Viewport3D
    from core.snap_engine import SnapPoint, SnapType

    vp = Viewport3D()
    vp._candidate_snaps = [
        SnapPoint(0, 0, 0, SnapType.ENDPOINT, "Endpoint 1"),
        SnapPoint(100, 0, 0, SnapType.MIDPOINT, "Midpoint 1"),
        SnapPoint(200, 0, 0, SnapType.GRID, "Grid Intersection"),
    ]
    vp._snap_cycle_index = 0

    assert vp._candidate_snaps[vp._snap_cycle_index].label == "Endpoint 1"

    vp._cycle_snap_point()
    assert vp._snap_cycle_index == 1
    assert vp._candidate_snaps[vp._snap_cycle_index].label == "Midpoint 1"

    vp._cycle_snap_point()
    assert vp._snap_cycle_index == 2
    assert vp._candidate_snaps[vp._snap_cycle_index].label == "Grid Intersection"

    # Wrap around
    vp._cycle_snap_point()
    assert vp._snap_cycle_index == 0


def test_keyboard_view_rotation(qapp):
    """Verifies that Ctrl+Arrow keys rotate camera elevation and azimuth."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.camera_rot_x = 30.0
    vp.camera_rot_y = 45.0

    # Ctrl + Right
    ev_right = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Right, Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(ev_right)
    assert vp.camera_rot_y == 60.0

    # Ctrl + Left
    ev_left = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Left, Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(ev_left)
    assert vp.camera_rot_y == 45.0

    # Ctrl + Up
    ev_up = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Up, Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(ev_up)
    assert vp.camera_rot_x == 45.0


def test_work_plane_mode_switching(qapp):
    """Verifies that set_work_plane_mode handles Global, View Plane, and Selected Part."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.scene_objects = [
        {"id": 1, "name": "C1", "type": "COLUMN", "cx": 2500, "cy": 3500, "cz": 1000, "dx": 300, "dy": 300, "dz": 4000, "visible": True}
    ]
    vp.selected_object_id = 1

    # Switch to Selected Part
    vp.set_work_plane_mode("Work Plane by Selected Part")
    assert vp.active_work_plane.origin == (2500.0, 3500.0, 1000.0)

    # Switch to Global
    vp.set_work_plane_mode("Global Origin (0,0,0)")
    assert vp.active_work_plane.origin == (0.0, 0.0, 0.0)
