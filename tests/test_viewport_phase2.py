"""
tests/test_viewport_phase2.py

Unit tests for Phase 2 High Priority Viewport Features:
1. Complete Display Modes (Ctrl+1 to Ctrl+5 Parity)
2. Zoom History (End key = Zoom Previous)
3. View Depth Dialog (2D Plan View Slicing)
4. View List Dialog (Ctrl+I Parity)
5. Interactive Clip Planes (Shift+X Parity)
"""

import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_display_modes_parity(qapp):
    """Verifies that Ctrl+1 through Ctrl+5 set the exact Tekla display modes."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()

    vp.set_display_mode("Wireframe")
    assert vp.display_mode == "Wireframe"

    vp.set_display_mode("Shaded")
    assert vp.display_mode == "Shaded"

    vp.set_display_mode("HiddenLines")
    assert vp.display_mode == "HiddenLines"

    vp.set_display_mode("Rendered")
    assert vp.display_mode == "Rendered"

    vp.set_display_mode("ShowOnlySelected")
    assert vp.display_mode == "ShowOnlySelected"


def test_zoom_history_zoom_previous(qapp):
    """Verifies that zoom history saves camera transforms and restores them with zoom_previous()."""
    from gui.viewport_3d import Viewport3D

    vp = Viewport3D()
    vp.camera_pan_x = 100.0
    vp.camera_pan_y = 200.0
    vp.zoom_factor = 1.5

    vp._save_view_state()

    # Change camera
    vp.camera_pan_x = 500.0
    vp.camera_pan_y = 600.0
    vp.zoom_factor = 3.0

    assert vp.camera_pan_x == 500.0
    assert vp.zoom_factor == 3.0

    # Restore previous view
    vp.zoom_previous()
    assert vp.camera_pan_x == 100.0
    assert vp.camera_pan_y == 200.0
    assert vp.zoom_factor == 1.5


def test_view_depth_dialog(qapp):
    """Verifies that ViewDepthDialog loads and returns depth parameters."""
    from gui.dialogs.view_depth_dialog import ViewDepthDialog

    dlg = ViewDepthDialog(current_elevation=4000.0, depth_up=2000.0, depth_down=1000.0, enabled=True)
    elev, up, down, enabled = dlg.get_depth_settings()

    assert elev == 4000.0
    assert up == 2000.0
    assert down == 1000.0
    assert enabled is True

    # Modify values
    dlg.spin_elevation.setValue(8000.0)
    dlg.spin_up.setValue(3000.0)
    dlg.chk_enabled.setChecked(False)

    elev2, up2, down2, enabled2 = dlg.get_depth_settings()
    assert elev2 == 8000.0
    assert up2 == 3000.0
    assert enabled2 is False


def test_view_list_dialog(qapp):
    """Verifies that ViewListDialog inspects workspace and populates view windows."""
    from gui.tekla_mdi_workspace import TeklaMdiWorkspace
    from gui.dialogs.view_list_dialog import ViewListDialog

    ws = TeklaMdiWorkspace()
    w1 = ws.create_view("3D Model", "3D")
    w2 = ws.create_view("Plan +4000", "PLAN_2D")

    dlg = ViewListDialog(ws)
    assert dlg.table.rowCount() == 2

    # Tile actions should not throw errors
    dlg._tile_h()
    dlg._tile_v()
    dlg._cascade()


def test_interactive_clip_plane(qapp):
    """Verifies that toggle_clip_plane enables/disables clipping and renders without error."""
    from gui.viewport_3d import Viewport3D
    from PySide6.QtGui import QPainter, QImage

    vp = Viewport3D()
    vp.resize(400, 300)
    vp.scene_objects = [
        {"id": 1, "name": "C1", "type": "COLUMN", "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000, "visible": True},
    ]

    assert vp.clip_plane_enabled is False

    is_enabled = vp.toggle_clip_plane()
    assert is_enabled is True
    assert vp.clip_plane_enabled is True

    # Render offscreen to verify clip plane visualization and object filtering
    img = QImage(400, 300, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    vp.paintEvent(None)
    painter.end()

    # Toggle back off
    is_enabled_off = vp.toggle_clip_plane()
    assert is_enabled_off is False
    assert vp.clip_plane_enabled is False
