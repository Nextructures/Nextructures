"""
tests/test_viewport_phase4.py

Unit tests for Phase 4 Tekla Viewport & Workflow Parity:
1. Work Area Full Lifecycle & O(1) Rendering Optimization
2. Persistent Measure Distance Tool (F key parity)
3. Interactive Rotation Center (V key snap & Ctrl+Middle Click)
4. Redraw View (Ctrl+R parity)
5. 2D Plane Level Stepping (PageUp / PageDown)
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


def test_work_area_lifecycle_and_rendering(qapp):
    """Verifies Fit Work Area to Model, Fit to Selected, and 2-Point Work Area tool."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {"id": 1, "name": "C1", "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0, "visible": True},
        {"id": 2, "name": "C2", "type": "COLUMN", "cx": 6000.0, "cy": 0.0, "cz": 2000.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0, "visible": True},
        {"id": 3, "name": "B1", "type": "BEAM", "cx": 3000.0, "cy": 0.0, "cz": 4000.0, "dx": 6000.0, "dy": 200.0, "dz": 300.0, "visible": True},
    ]

    # 1. Fit Work Area to Entire Model
    vp.fit_work_area_to_entire_model()
    assert vp.work_area is not None
    min_x, min_y, min_z, max_x, max_y, max_z = vp.work_area
    assert min_x < 0.0
    assert max_x > 6000.0
    assert min_z < 2000.0
    assert max_z > 4000.0

    # 2. Fit Work Area to Selected Parts
    vp.selected_object_id = 1
    vp.selected_object_ids = [1]
    vp.fit_work_area_to_selected_parts()
    sel_min_x, sel_min_y, sel_min_z, sel_max_x, sel_max_y, sel_max_z = vp.work_area
    assert sel_min_x < 0.0
    assert sel_max_x > 0.0
    assert sel_max_x < 3000.0  # Should NOT enclose C2 at 6000

    # 3. Fit Work Area Using Two Points
    vp.fit_work_area_using_two_points()
    assert vp.active_tool == "FIT_WORK_AREA_2_POINTS"

    # Click first point
    pt1_screen = vp._project_3d_to_2d(-1000.0, -1000.0, 0.0)
    center_x = vp.width() / 2.0 + vp.camera_pan_x
    center_y = vp.height() / 2.0 + vp.camera_pan_y
    pos1 = QPointF(pt1_screen.x() * vp.zoom_factor + center_x, pt1_screen.y() * vp.zoom_factor + center_y)

    ev1 = QMouseEvent(QMouseEvent.Type.MouseButtonPress, pos1, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    vp.mousePressEvent(ev1)
    assert vp._work_area_start_point is not None

    # Click second point
    pt2_screen = vp._project_3d_to_2d(8000.0, 5000.0, 0.0)
    pos2 = QPointF(pt2_screen.x() * vp.zoom_factor + center_x, pt2_screen.y() * vp.zoom_factor + center_y)
    ev2 = QMouseEvent(QMouseEvent.Type.MouseButtonPress, pos2, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    vp.mousePressEvent(ev2)

    assert vp.active_tool == "SELECT"
    assert vp._work_area_start_point is None
    assert vp.work_area is not None
    w_min_x, w_min_y, _, w_max_x, w_max_y, _ = vp.work_area
    assert w_max_x > w_min_x


def test_persistent_measurement_parity(qapp):
    """Verifies that Measure Tool (F key) measures 3D distance, saves active_measurement, and emits status prompt."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {"id": 1, "name": "C1", "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0, "visible": True},
        {"id": 2, "name": "C2", "type": "COLUMN", "cx": 6000.0, "cy": 0.0, "cz": 2000.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0, "visible": True},
    ]

    prompts = []
    vp.command_prompt_changed.connect(lambda p: prompts.append(p))

    # Activate Measure via 'F' key
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F, Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(key_event)
    assert vp.active_tool == "MEASURE"

    # Click Point 1 at (0, 0, 0)
    pt1_screen = vp._project_3d_to_2d(0.0, 0.0, 0.0)
    cx = vp.width() / 2.0 + vp.camera_pan_x
    cy = vp.height() / 2.0 + vp.camera_pan_y
    pos1 = QPointF(pt1_screen.x() * vp.zoom_factor + cx, pt1_screen.y() * vp.zoom_factor + cy)
    vp.create_element_at_clicked_location(pos1)

    assert vp.measure_start_point is not None
    assert any("second measurement point" in p.lower() for p in prompts)

    # Click Point 2 at (6000, 0, 0)
    pt2_screen = vp._project_3d_to_2d(6000.0, 0.0, 0.0)
    pos2 = QPointF(pt2_screen.x() * vp.zoom_factor + cx, pt2_screen.y() * vp.zoom_factor + cy)
    vp.create_element_at_clicked_location(pos2)

    # Active measurement must persist
    assert vp.active_measurement is not None
    assert vp.active_measurement["dist"] > 1000.0
    assert abs(vp.active_measurement["dx"]) > 1000.0
    assert any("measured:" in p.lower() for p in prompts)
    assert vp.active_tool == "SELECT"


def test_rotation_point_v_and_ctrl_middle(qapp):
    """Verifies V key snap picking and Ctrl+MiddleButton instant pivot setting."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {"id": 1, "name": "C1", "type": "COLUMN", "cx": 2500.0, "cy": 1500.0, "cz": 2000.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0, "visible": True},
    ]

    prompts = []
    vp.command_prompt_changed.connect(lambda p: prompts.append(p))

    # 1. 'V' key mode
    key_v = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_V, Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(key_v)
    assert vp.is_picking_rotation_point is True
    assert any("pick view rotation point" in p.lower() for p in prompts)

    # Click to set rotation point near C1
    pt = vp._project_3d_to_2d(2500.0, 1500.0, 2000.0)
    cx = vp.width() / 2.0 + vp.camera_pan_x
    cy = vp.height() / 2.0 + vp.camera_pan_y
    pos = QPointF(pt.x() * vp.zoom_factor + cx, pt.y() * vp.zoom_factor + cy)
    ev_click = QMouseEvent(QMouseEvent.Type.MouseButtonPress, pos, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    vp.mousePressEvent(ev_click)

    assert vp.is_picking_rotation_point is False
    assert vp.rotation_point_3d is not None

    # 2. Ctrl + Middle Click instant pivot
    ev_ctrl_middle = QMouseEvent(QMouseEvent.Type.MouseButtonPress, pos, Qt.MouseButton.MiddleButton, Qt.MouseButton.MiddleButton, Qt.KeyboardModifier.ControlModifier)
    vp.mousePressEvent(ev_ctrl_middle)
    assert vp.rotation_point_3d is not None
    assert any("rotation point set" in p.lower() for p in prompts)


def test_redraw_view_clears_temp_graphics(qapp):
    """Verifies Ctrl+R redraw_view resets measurements and temporary graphics."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.active_measurement = {"p1": (0, 0, 0), "p2": (5000, 0, 0), "dist": 5000.0, "dx": 5000.0, "dy": 0.0, "dz": 0.0}
    vp.measure_start_point = (0, 0, 0)
    vp._work_area_start_point = (100, 100, 0)

    # Trigger Redraw View via Ctrl+R
    key_r = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_R, Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(key_r)

    assert vp.active_measurement is None
    assert vp.measure_start_point is None
    assert vp._work_area_start_point is None


def test_2d_plane_level_stepping(qapp):
    """Verifies PageUp and PageDown step through detected elevation levels in slice_mgr."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.slice_mgr.detected_levels = [0.0, 4000.0, 8000.0, 12000.0]
    vp.slice_mgr.set_active_elevation(0.0)

    # Step up
    vp.step_level_up()
    assert vp.slice_mgr.active_elevation == 4000.0

    vp.step_level_up()
    assert vp.slice_mgr.active_elevation == 8000.0

    # Step down
    vp.step_level_down()
    assert vp.slice_mgr.active_elevation == 4000.0
