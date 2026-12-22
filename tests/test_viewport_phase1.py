"""
tests/test_viewport_phase1.py

Unit tests for Phase 1 Critical Viewport Gaps:
1. Box/Area Selection (Window vs Crossing)
2. Ghost Previews during Placement (Column, Beam, Plate)
3. Zoom to Selected (Shift+Insert)
4. Select All (Ctrl+A)
5. Live XYZ Coordinates in Status Bar
6. Step-by-Step Command Prompts
"""

import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_select_all_parity(qapp):
    """Verifies that Ctrl+A selects ALL visible objects in the scene."""
    from gui.main_window import MainWindow

    win = MainWindow()
    win.viewport.scene_objects = [
        {"id": 10, "name": "C1", "type": "COLUMN", "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000, "visible": True},
        {"id": 20, "name": "C2", "type": "COLUMN", "cx": 6000, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000, "visible": True},
        {"id": 30, "name": "B1", "type": "BEAM", "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000, "dy": 200, "dz": 300, "visible": True},
    ]

    win._select_all()
    assert len(win.viewport.selected_object_ids) == 3
    assert set(win.viewport.selected_object_ids) == {10, 20, 30}


def test_box_selection_window_vs_crossing(qapp):
    """
    Verifies that:
    - Left-to-Right drag = Window selection (only fully enclosed elements)
    - Right-to-Left drag = Crossing selection (intersecting elements)
    """
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {"id": 1, "name": "C1", "type": "COLUMN", "cx": 0, "cy": 0, "cz": 0, "dx": 200, "dy": 200, "dz": 4000, "visible": True},
        {"id": 2, "name": "C2", "type": "COLUMN", "cx": 5000, "cy": 0, "cz": 0, "dx": 200, "dy": 200, "dz": 4000, "visible": True},
    ]

    # Test projection
    rect1 = vp._project_object_to_screen_rect(vp.scene_objects[0])
    rect2 = vp._project_object_to_screen_rect(vp.scene_objects[1])
    assert rect1.isValid()
    assert rect2.isValid()

    # Window Selection (Left to Right): Box enclosing ONLY C1
    start_pos = QPointF(rect1.left() - 20, rect1.top() - 20)
    end_pos = QPointF(rect1.right() + 20, rect1.bottom() + 20)
    assert end_pos.x() > start_pos.x()  # L -> R
    vp._finish_box_select(start_pos, end_pos)
    assert 1 in vp.selected_object_ids
    assert 2 not in vp.selected_object_ids

    # Crossing Selection (Right to Left): Box touching edge of C2
    start_pos_cr = QPointF(rect2.center().x() + 10, rect2.center().y() + 10)
    end_pos_cr = QPointF(rect2.center().x() - 10, rect2.center().y() - 10)
    assert end_pos_cr.x() < start_pos_cr.x()  # R -> L
    vp._finish_box_select(start_pos_cr, end_pos_cr)
    assert 2 in vp.selected_object_ids


def test_zoom_to_selected(qapp):
    """Verifies that zoom_to_selected adjusts camera pan, zoom, and pivot to frame selected elements."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.resize(1000, 800)
    vp.scene_objects = [
        {"id": 1, "name": "C1", "type": "COLUMN", "cx": 3000, "cy": 4000, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000, "visible": True},
    ]
    vp.selected_object_id = 1
    vp.selected_object_ids = [1]

    initial_pan_x = vp.camera_pan_x
    initial_zoom = vp.zoom_factor

    vp.zoom_to_selected()

    assert vp.rotation_point_3d == (3000.0, 4000.0, 2000.0)
    # Camera pan should have been adjusted to center the element
    assert vp.camera_pan_x != initial_pan_x or vp.camera_pan_y != 0.0
    assert vp.zoom_factor > 0.0


def test_command_prompts_and_coordinates(qapp):
    """Verifies that tool changes and cursor movements emit prompts and coordinates."""
    from gui.main_window import MainWindow

    win = MainWindow()

    prompts_received = []
    coords_received = []

    win.viewport.command_prompt_changed.connect(lambda p: prompts_received.append(p))
    win.viewport.cursor_coordinates_changed.connect(lambda x, y, z: coords_received.append((x, y, z)))

    # Test tool change prompt
    win.viewport.set_tool("CREATE_COLUMN")
    assert any("column" in p.lower() for p in prompts_received)

    win.viewport.set_tool("CREATE_BEAM")
    assert any("start point" in p.lower() for p in prompts_received)

    # Test bottom bar coordinates update
    win.selection_snap_bar.set_coordinates(1250.0, -3500.0, 4000.0)
    assert "1250" in win.selection_snap_bar.lbl_coords.text()
    assert "-3500" in win.selection_snap_bar.lbl_coords.text()
    assert "4000" in win.selection_snap_bar.lbl_coords.text()


def test_ghost_preview_methods_exist(qapp):
    """Verifies that the ghost preview logic in _draw_snap_preview runs without throwing errors."""
    from gui.viewport_3d import Viewport3D
    from PySide6.QtGui import QPainter, QImage

    vp = Viewport3D()
    vp.resize(400, 300)
    vp._current_mouse_pos = QPointF(200, 150)

    # Render offscreen to exercise paintEvent and _draw_snap_preview
    img = QImage(400, 300, QImage.Format.Format_ARGB32)
    painter = QPainter(img)

    vp.set_tool("CREATE_COLUMN")
    vp.paintEvent(None)

    vp.set_tool("CREATE_BEAM")
    vp.beam_start_point = (0.0, 0.0, 4000.0)
    vp.paintEvent(None)

    vp.set_tool("CREATE_PLATE")
    vp.paintEvent(None)

    painter.end()
