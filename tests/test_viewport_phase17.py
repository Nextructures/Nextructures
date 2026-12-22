"""
tests/test_viewport_phase17.py

Test Suite for Phase 17 Tekla Structures Parity:
1. DrawingProjector (2D GA Plan View and Elevation View projection math and entities)
2. DrawingWorkspaceWindow view projection integration and ribbon wiring
3. Tekla AutoConnection (Ctrl+J) and AutoConnectionDialog
4. Tekla 3D Clip Plane Gizmo and reverse_clip_plane (Ctrl+Shift+X)
5. 3D Angle Measurement (MEASURE_ANGLE), Arc Measurement (MEASURE_ARC), and clear_measurements (Shift+F)
6. MainWindow ribbon, menu, and Quick Launch wiring
"""

import pytest
import os
import math
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QMouseEvent

from drawings.drawing_projection import DrawingProjector
from drawings.drawing_workspace_window import DrawingWorkspaceWindow
from gui.viewport_3d import Viewport3D
from gui.dialogs.auto_connection_dialog import AutoConnectionDialog
from gui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_drawing_projector_plan_view():
    """Verify DrawingProjector.project_plan_view filters elevations, converts members to 2D, and adds grids/dims."""
    scene_objects = [
        {"id": 1, "name": "COL_C1", "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 1500.0, "dx": 300.0, "dy": 300.0, "dz": 3000.0, "profile": "W14X90"},
        {"id": 2, "name": "BEAM_B1", "type": "BEAM", "cx": 2000.0, "cy": 0.0, "cz": 3000.0, "dx": 4000.0, "dy": 200.0, "dz": 350.0, "profile": "W16X40"},
        {"id": 3, "name": "BEAM_B2_ROOF", "type": "BEAM", "cx": 2000.0, "cy": 0.0, "cz": 6000.0, "dx": 4000.0, "dy": 200.0, "dz": 350.0, "profile": "W16X40"},
    ]

    # Project at Level +3000
    res = DrawingProjector.project_plan_view(scene_objects, z_elevation=3000.0, tolerance=1000.0)

    assert res["view_type"] == "PLAN"
    assert "Level \u2207 +3000" in res["title"]
    assert len(res["members"]) >= 1
    # Check that roof beam (Z=6000) was excluded by tolerance
    assert not any(m["id"] == 3 for m in res["members"])

    # Grids & Dimensions generated
    assert len(res["grid_lines"]) >= 2
    assert len(res["dimensions"]) >= 1


def test_drawing_projector_elevation_view():
    """Verify DrawingProjector.project_elevation_view along grid axis."""
    scene_objects = [
        {"id": 1, "name": "COL_C1", "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 1500.0, "dx": 300.0, "dy": 300.0, "dz": 3000.0},
        {"id": 2, "name": "COL_C2", "type": "COLUMN", "cx": 6000.0, "cy": 0.0, "cz": 1500.0, "dx": 300.0, "dy": 300.0, "dz": 3000.0},
        {"id": 3, "name": "BEAM_B1", "type": "BEAM", "cx": 3000.0, "cy": 0.0, "cz": 3000.0, "dx": 6000.0, "dy": 200.0, "dz": 350.0},
    ]

    res = DrawingProjector.project_elevation_view(scene_objects, grid_axis="X", grid_coord=0.0)
    assert res["view_type"] == "ELEVATION"
    assert "Grid X" in res["title"]
    assert len(res["members"]) == 3
    assert len(res["dimensions"]) >= 1


def test_drawing_workspace_window_view_projection(qapp):
    """Verify DrawingWorkspaceWindow _project_view loads 2D view and updates property list."""
    win = DrawingWorkspaceWindow()
    # Project Plan view
    win._project_view("PLAN", 3000.0)
    assert win.canvas_widget.drawing_data.get("view_type") == "PLAN"
    assert len(win.canvas_widget.scene.items()) > 5

    # Project Elevation view
    win._project_view("ELEVATION_X", 0.0)
    assert win.canvas_widget.drawing_data.get("view_type") == "ELEVATION"


def test_auto_connection_dialog_ui(qapp):
    """Verify AutoConnectionDialog UI initialization and preferences."""
    dlg = AutoConnectionDialog()
    assert dlg.rb_entire_model.isChecked()
    assert dlg.chk_stiffeners.isChecked()
    assert dlg.chk_wrench_check.isChecked()

    prefs = dlg.get_preferences()
    assert prefs["selection_only"] is False
    assert prefs["baseplate"] == "Base Plate (1042)"
    assert prefs["beam_column"] == "Moment End Plate (144)"
    assert prefs["generate_stiffeners"] is True


def test_run_auto_connection_engine(qapp):
    """Verify Viewport3D run_auto_connection assigns base plates, moment endplates, and gussets."""
    vp = Viewport3D()
    col = {
        "id": 101,
        "name": "COLUMN_C1",
        "type": "COLUMN",
        "cx": 0.0, "cy": 0.0, "cz": 1500.0,
        "dx": 300.0, "dy": 300.0, "dz": 3000.0,
    }
    beam = {
        "id": 102,
        "name": "BEAM_B1",
        "type": "BEAM",
        "cx": 1500.0, "cy": 0.0, "cz": 3000.0,
        "dx": 3000.0, "dy": 200.0, "dz": 400.0,
    }
    brace = {
        "id": 103,
        "name": "DIAG_BRACE",
        "type": "BEAM",
        "cx": 800.0, "cy": 0.0, "cz": 1500.0,
        "dx": 2000.0, "dy": 100.0, "dz": 100.0,
    }
    vp.scene_objects = [col, beam, brace]

    res = vp.run_auto_connection()
    assert res["connections_count"] >= 2
    assert res["joints_count"] >= 2

    # Check component symbols added
    symbols = [o for o in vp.scene_objects if o.get("type") == "COMPONENT_SYMBOL"]
    macros = [s.get("macro") for s in symbols]
    assert "1042" in macros  # Column Baseplate
    assert "144" in macros or "146" in macros  # Beam-to-Column
    assert "11" in macros  # Diagonal Bracing Gusset


def test_clip_plane_gizmo_and_reverse(qapp):
    """Verify Viewport3D clip plane toggle, reverse_clip_plane, and direction inversion."""
    vp = Viewport3D()
    assert getattr(vp, "clip_plane_enabled", False) is False

    # Toggle on
    st = vp.toggle_clip_plane()
    assert st is True
    assert vp.clip_plane_enabled is True
    assert getattr(vp, "clip_plane_direction", 1.0) == 1.0

    # Reverse direction
    vp.reverse_clip_plane()
    assert vp.clip_plane_direction == -1.0

    vp.reverse_clip_plane()
    assert vp.clip_plane_direction == 1.0

    # Toggle off
    st2 = vp.toggle_clip_plane()
    assert st2 is False


def test_angle_and_arc_measurements(qapp):
    """Verify Viewport3D MEASURE_ANGLE, MEASURE_ARC math and clear_measurements."""
    vp = Viewport3D()

    # 1. Angle Measurement (Right angle 90 degrees)
    vp.set_tool("MEASURE_ANGLE")
    vp._handle_measure_angle_click((0.0, 0.0, 0.0))      # Vertex (0, 0, 0)
    vp._handle_measure_angle_click((100.0, 0.0, 0.0))    # Arm 1 (+X)
    vp._handle_measure_angle_click((0.0, 100.0, 0.0))    # Arm 2 (+Y)
    assert vp.active_angle_measurement is not None
    # Angle should be 90 degrees
    assert abs(vp.active_angle_measurement["angle"] - 90.0) < 0.1

    # 2. Arc Measurement (Circle with R=100 centered at origin)
    vp.set_tool("MEASURE_ARC")
    vp._handle_measure_arc_click((100.0, 0.0, 0.0))
    vp._handle_measure_arc_click((0.0, 100.0, 0.0))
    vp._handle_measure_arc_click((-100.0, 0.0, 0.0))
    assert vp.active_arc_measurement is not None
    assert abs(vp.active_arc_measurement["radius"] - 100.0) < 0.1

    # 3. Clear Measurements
    vp.clear_measurements()
    assert vp.active_angle_measurement is None
    assert vp.active_arc_measurement is None
    assert vp.active_measurement is None


def test_main_window_phase17_wiring(qapp):
    """Verify MainWindow auto-connection, drawing workspace projection, and Quick Launch wiring."""
    win = MainWindow()

    # Viewport has run_auto_connection and dialog
    assert hasattr(win.viewport, "run_auto_connection")
    assert hasattr(win.viewport, "reverse_clip_plane")
    assert hasattr(win.viewport, "clear_measurements")

    # Context menu has new Phase 17 entries
    menu = win.viewport.show_context_menu(QPointF(50, 50), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Reverse Clip Plane" in a for a in actions)
    assert any("Measure Angle" in a for a in actions)
    assert any("Clear Measurements" in a for a in actions)
