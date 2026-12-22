"""
test_sprint16_grid_views_multiview.py

Unit tests for Sprint 16:
- Auto Grid Views Generator Wizard (gui/dialogs/grid_views_dialog.py)
- Multi-View Manager & Viewport Tiling (gui/main_window.py)
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication

from gui.dialogs.grid_views_dialog import GridViewsDialog
from gui.main_window import MainWindow, MultiViewManager

app = QApplication.instance() or QApplication(sys.argv)


def test_grid_views_dialog_default_generation():
    """Verify GridViewsDialog default coordinate parsing & view generation."""
    dlg = GridViewsDialog()
    views = dlg.get_generated_views()
    assert len(views) > 0

    view_names = [v["name"] for v in views]
    # Check required elevation & plan views per spec
    assert any("Grid Axis A" in name for name in view_names)
    assert any("Grid Axis B" in name for name in view_names)
    assert any("Grid Axis 1" in name for name in view_names)
    assert any("Top Elevation +0" in name for name in view_names)
    assert any("Top Elevation +4000" in name for name in view_names)

    # Check planes and directions
    axis_a = next(v for v in views if v["label"] == "A")
    assert axis_a["plane"] == "XZ"
    assert axis_a["axis"] == "Y"
    assert axis_a["coordinate"] == 0.0

    axis_1 = next(v for v in views if v["label"] == "1")
    assert axis_1["plane"] == "YZ"
    assert axis_1["axis"] == "X"
    assert axis_1["coordinate"] == 0.0

    top_4000 = next(v for v in views if v["coordinate"] == 4000.0 and v["axis"] == "Z")
    assert top_4000["plane"] == "XY"
    assert top_4000["type"] == "PLAN_XY"

    dlg.close()


def test_grid_views_dialog_custom_inputs():
    """Verify GridViewsDialog with custom grid coordinates and labels."""
    dlg = GridViewsDialog()
    dlg.edit_x_coords.setText("0 5000 10000")
    dlg.edit_x_labels.setText("X1 X2 X3")

    dlg.edit_y_coords.setText("0 8000")
    dlg.edit_y_labels.setText("Y1 Y2")

    dlg.edit_z_levels.setText("0 3500 7000")
    dlg.edit_z_labels.setText("+0 +3500 +7000")

    views = dlg.generate_views()
    assert len(views) == 3 + 2 + 3  # 8 total grid views

    selected_emitted = []
    dlg.view_selected.connect(lambda v: selected_emitted.append(v))

    dlg.table_views.selectRow(1)
    selected_view = dlg.get_selected_view()
    assert selected_view is not None

    dlg._open_selected_view()
    assert len(selected_emitted) == 1
    assert selected_emitted[0] == selected_view
    dlg.close()


def test_main_window_multiview_and_tiling():
    """Verify MainWindow MultiViewManager, Ctrl+I tiling, and Ctrl+L Grid Views dialog integration."""
    win = MainWindow()
    win.show()

    assert hasattr(win, "multi_view_mgr")
    assert isinstance(win.multi_view_mgr, MultiViewManager)
    assert hasattr(win, "viewport")
    assert hasattr(win, "viewport_2d")

    # Verify scene data sharing between concurrent 3D and 2D viewports
    assert win.viewport_2d.scene_objects is win.viewport.scene_objects

    # Test toggling side-by-side tiling (Ctrl+I)
    assert not win.multi_view_mgr.is_tiled
    win._toggle_viewport_tiling()
    assert win.multi_view_mgr.is_tiled
    assert win.multi_view_mgr.splitter.isVisible()

    win._toggle_viewport_tiling()
    assert not win.multi_view_mgr.is_tiled

    # Test loading grid views into 2D viewport
    view_data = {
        "name": "Grid Axis B",
        "plane": "XZ",
        "axis": "Y",
        "label": "B",
        "coordinate": 6000.0,
        "description": "Elevation View along Y = 6000 mm"
    }
    win._on_grid_view_selected(view_data)
    assert win.viewport_2d.is_ortho
    assert "Grid Axis B" in win.multi_view_mgr.hdr_2d.text()

    # Verify adding elements syncs across 2D & 3D viewports
    col_obj = {
        "id": 999,
        "name": "COLUMN C_TEST",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "class": "1",
        "cx": 0, "cy": 6000, "cz": 2000,
        "dx": 260, "dy": 260, "dz": 4000
    }
    win.viewport.scene_objects.append(col_obj)
    assert col_obj in win.viewport_2d.scene_objects

    win.close()
