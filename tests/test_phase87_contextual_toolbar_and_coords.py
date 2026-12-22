import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPoint
from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.selection_snap_toolbar import TeklaBottomBar
from gui.viewport_3d import Viewport3D
from core.work_plane import WorkPlane


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_contextual_toolbar_pin_and_grip(qapp):
    """Verify that FloatingMiniToolbar has grip handle, pin button, and pin toggling."""
    tb = FloatingMiniToolbar()
    assert hasattr(tb, "grip_handle")
    assert tb.grip_handle.toolTip() == "Drag Contextual Toolbar (Tekla parity)"
    
    assert hasattr(tb, "btn_pin")
    assert tb.btn_pin.isCheckable()
    assert not tb.is_pinned

    # Toggle pin
    tb.btn_pin.setChecked(True)
    assert tb.is_pinned is True

    tb.btn_pin.setChecked(False)
    assert tb.is_pinned is False


def test_contextual_toolbar_pinned_glide_suppression(qapp):
    """Verify that Viewport3D does not move toolbar when it is pinned."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.load_sample_scene()
    vp.show_contextual_toolbar = True

    tb = vp.mini_toolbar
    assert tb is not None
    tb.move(100, 150)
    tb.is_pinned = True

    # Call glide to different target
    vp._glide_mini_toolbar_to(400, 300)

    # Position must stay at pinned location
    assert tb.pos().x() == 100
    assert tb.pos().y() == 150


def test_bottom_bar_xyz_and_uvw_coordinates(qapp):
    """Verify that TeklaBottomBar properly formats global XYZ and local UVW coordinates."""
    bar = TeklaBottomBar()

    # Global coordinates
    bar.set_coordinates(12000.4, 6000.1, 3200.8, coord_system="XYZ")
    assert "X: 12000" in bar.lbl_coords.text()
    assert "Y: 6000" in bar.lbl_coords.text()
    assert "Z: 3201" in bar.lbl_coords.text()
    assert "mm" in bar.lbl_coords.text()

    # Local work plane coordinates
    bar.set_coordinates(4500.0, -1200.0, 750.0, coord_system="UVW")
    assert "U: 4500" in bar.lbl_coords.text()
    assert "V: -1200" in bar.lbl_coords.text()
    assert "W: 750" in bar.lbl_coords.text()
    assert "mm" in bar.lbl_coords.text()


def test_work_plane_coordinate_transformation(qapp):
    """Verify that local work plane computes correct (U, V, W) coordinates."""
    # Work plane translated by (1000, 2000, 3000)
    wp = WorkPlane(origin=(1000.0, 2000.0, 3000.0), u_axis=(1.0, 0.0, 0.0), v_axis=(0.0, 1.0, 0.0), w_normal=(0.0, 0.0, 1.0))
    assert not wp.is_global

    # Point at global (6000, 8000, 3000) should be local (5000, 6000, 0)
    u, v, w = wp.to_local(6000.0, 8000.0, 3000.0)
    assert abs(u - 5000.0) < 1e-4
    assert abs(v - 6000.0) < 1e-4
    assert abs(w - 0.0) < 1e-4


def test_main_window_cursor_coordinates_live_signal(qapp):
    """Verify that MainWindow receives cursor_coordinates_changed without TypeError."""
    from gui.main_window import MainWindow
    win = MainWindow()
    
    # Global work plane
    win.viewport.active_work_plane = WorkPlane.global_plane()
    win.viewport.cursor_coordinates_changed.emit(1200.0, 3400.0, 5600.0)
    assert "X: 1200" in win.selection_snap_bar.lbl_coords.text()
    assert "Y: 3400" in win.selection_snap_bar.lbl_coords.text()

    # Custom local work plane (U, V, W)
    custom_wp = WorkPlane(origin=(1000.0, 1000.0, 1000.0), u_axis=(1.0, 0.0, 0.0), v_axis=(0.0, 1.0, 0.0), w_normal=(0.0, 0.0, 1.0))
    win.viewport.active_work_plane = custom_wp
    win.viewport.cursor_coordinates_changed.emit(2500.0, 3500.0, 1000.0)
    assert "U: 1500" in win.selection_snap_bar.lbl_coords.text()
    assert "V: 2500" in win.selection_snap_bar.lbl_coords.text()
    assert "W: 0" in win.selection_snap_bar.lbl_coords.text()

    win.close()
