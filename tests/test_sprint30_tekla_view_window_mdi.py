"""
test_sprint30_tekla_view_window_mdi.py

Comprehensive test suite verifying Sprint 30:
1. Tekla Structures MDI Workspace and TeklaViewWindow with native window controls:
   - Minimize [_], Maximize / Fullscreen [\u25a1], Restore [\u2750], and Close [[X]].
2. Clean canvas real estate:
   - Zero tabs or buttons mentioning "3D Perspective View" or "2D Grid Plan View"
   - Viewport3D overlay preset buttons hidden by default (show_preset_buttons = False)
3. Ctrl+P seamless 3D Iso <-> 2D Plane flipping with projection badge synchronization
4. Multi-view tiling (vertical side-by-side & horizontal stacking) and window cycling (Ctrl+Tab)
5. Shared scene objects and cross-viewport selection synchronization
"""

import pytest
from PySide6.QtWidgets import QApplication, QTabWidget
from PySide6.QtCore import Qt

from gui.tekla_mdi_workspace import TeklaMdiWorkspace, TeklaViewWindow, TeklaViewTitleBar
from gui.main_window import MainWindow, MultiViewManager


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_tekla_view_title_bar_controls(qapp):
    """Verifies TeklaViewTitleBar displays view name, projection badge, and standard window buttons."""
    bar = TeklaViewTitleBar(title="View 1 - 3d")
    assert bar.lbl_title.text() == "View 1 - 3d"
    assert bar.btn_min.text() == "\U0001f5d5"
    assert bar.btn_max.text() == "\U0001f5d6"
    assert bar.btn_close.text() == "[X]"

    # Verify badge update for 2D vs 3D
    bar.set_projection_badge("Plane 2D (Top)", is_2d=True)
    assert "Plane 2D" in bar.lbl_badge.text()

    bar.set_projection_badge("3D Iso", is_2d=False)
    assert "3D Iso" in bar.lbl_badge.text()

    # Verify maximized icon update
    bar.set_maximized_icon(True)
    assert bar.btn_max.text() == "\U0001f5d7"
    bar.set_maximized_icon(False)
    assert bar.btn_max.text() == "\U0001f5d6"


def test_tekla_view_window_controls(qapp):
    """Verifies TeklaViewWindow acts as a frameless MDI subwindow with window controls."""
    ws = TeklaMdiWorkspace()
    ws.resize(1000, 700)
    ws.show()

    shared_scene = [{"id": 1, "type": "COLUMN", "name": "C1"}]
    view_win = ws.create_view(name="View 1 - 3d", view_type="3D", shared_scene=shared_scene, maximized=False)

    assert view_win.view_name == "View 1 - 3d"
    assert view_win.viewport is not None
    assert not view_win.viewport.show_preset_buttons  # Clean canvas: overlay buttons hidden
    assert view_win.viewport.scene_objects == shared_scene

    # Test Maximize / Restore
    view_win.showMaximized()
    assert view_win.isMaximized()
    assert view_win.custom_title_bar.btn_max.text() == "\U0001f5d7"

    view_win.showNormal()
    assert not view_win.isMaximized()
    assert view_win.custom_title_bar.btn_max.text() == "\U0001f5d6"

    # Test Minimize
    view_win.showMinimized()
    assert view_win.isMinimized()

    ws.close()


def test_ctrl_p_2d_3d_flipping(qapp):
    """Verifies exact Tekla Ctrl+P flipping between 3D Iso and 2D Plane view."""
    ws = TeklaMdiWorkspace()
    ws.resize(1000, 700)
    ws.show()

    view_win = ws.create_view(name="View 1 - 3d", view_type="3D", preset="ISO")
    assert view_win.viewport.camera_rot_x == 30.0
    assert view_win.viewport.camera_rot_y == 145.0
    assert view_win.viewport.is_ortho

    # Flip to 2D Plane (Ctrl+P)
    view_win.toggle_plane_2d_3d()
    assert view_win.viewport.camera_rot_x == 90.0
    assert view_win.viewport.camera_rot_y == 0.0
    assert view_win.viewport.is_ortho
    assert "Plane 2D" in view_win.custom_title_bar.lbl_badge.text()

    # Flip back to 3D Iso (Ctrl+P)
    view_win.toggle_plane_2d_3d()
    assert view_win.viewport.camera_rot_x == 30.0
    assert view_win.viewport.camera_rot_y == 145.0
    assert view_win.viewport.is_ortho
    assert "3D" in view_win.custom_title_bar.lbl_badge.text()

    ws.close()


def test_tekla_mdi_tiling_and_cycling(qapp):
    """Verifies tiling windows side-by-side / stacked and cycling with Ctrl+Tab."""
    ws = TeklaMdiWorkspace()
    ws.resize(1200, 800)
    ws.show()

    v1 = ws.create_view("View 1 - 3d", view_type="3D", maximized=False)
    v2 = ws.create_view("Plan at +0.000", view_type="PLAN_XY", maximized=False)

    assert len(ws.get_open_view_windows()) == 2

    # Tile Vertically (side by side)
    ws.tile_vertically()
    assert not v1.isMaximized()
    assert not v2.isMaximized()
    assert v1.width() > 0
    assert v2.width() > 0
    # Window 2 should be positioned to the right of Window 1
    assert v2.x() >= v1.x() + v1.width() - 5

    # Tile Horizontally (stacked)
    ws.tile_horizontally()
    assert v2.y() >= v1.y() + v1.height() - 5

    # Cycling views (Ctrl+Tab)
    ws.setActiveSubWindow(v1)
    assert ws.get_active_view_window() == v1
    ws.cycle_next_view()
    assert ws.get_active_view_window() == v2

    ws.close()


def test_main_window_clean_canvas_and_mdi_integration(qapp):
    """Verifies MainWindow eliminates QTabWidget tabs and integrates Tekla MDI workspace."""
    win = MainWindow()
    win.show()

    assert hasattr(win, "multi_view_mgr")
    assert isinstance(win.multi_view_mgr, MultiViewManager)
    assert hasattr(win.multi_view_mgr, "workspace")
    assert isinstance(win.multi_view_mgr.workspace, TeklaMdiWorkspace)

    # Verify NO QTabWidget in MultiViewManager's main layout (reclaimed canvas space)
    for i in range(win.multi_view_mgr.layout_main.count()):
        item = win.multi_view_mgr.layout_main.itemAt(i)
        assert not isinstance(item.widget(), QTabWidget), "QTabWidget must not exist in MultiViewManager canvas!"

    # Verify primary view is maximized
    open_windows = win.multi_view_mgr.workspace.get_open_view_windows()
    assert len(open_windows) >= 1
    active_win = win.multi_view_mgr.workspace.get_active_view_window()
    assert active_win is not None
    assert active_win.view_name == "View 1 - 3d"
    assert active_win.isMaximized()

    # Verify Ctrl+P on MainWindow flips active view
    win._toggle_projection()
    assert active_win.viewport.camera_rot_x == 90.0
    assert "2D ORTHOGRAPHIC" in win.status_label.text()

    win._toggle_projection()
    assert active_win.viewport.camera_rot_x == 30.0
    assert "3D ISO" in win.status_label.text()

    # Verify Tiling (Ctrl+I)
    assert not win.multi_view_mgr.is_tiled
    win._toggle_viewport_tiling()
    assert win.multi_view_mgr.is_tiled

    win._toggle_viewport_tiling()
    assert not win.multi_view_mgr.is_tiled
    assert active_win.isMaximized()

    # Verify shared scene sync
    test_beam = {
        "id": 8888,
        "name": "B_MDI_TEST",
        "type": "BEAM",
        "profile": "W16X40",
        "material": "A992",
        "class": "2",
        "cx": 1000, "cy": 1000, "cz": 3000,
        "dx": 4000, "dy": 0, "dz": 0
    }
    win.viewport.scene_objects.append(test_beam)
    assert test_beam in win.multi_view_mgr.viewport_2d.scene_objects

    win.close()
