"""
tests/test_v3_release_features.py

Unit and integration tests for Nextructures 2026 Release v3 (v2026.3.0):
1. Tools menu categorized submenus and light-theme stylesheet styling.
2. Viewport close -> Empty workspace overlay visibility and 1-click recovery.
3. Automatic 3D viewport restoration and suggestions on New Model and Open Model.
4. Floating Mini Toolbar and Selection/Snap Toolbar UI/UX styling.
5. Version metadata verification (2026.3.0).
"""

import os
import pytest
from PySide6.QtWidgets import QApplication, QMenu, QWidget
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QKeySequence

from core.version import __version__, DISPLAY_VERSION, get_version_info
from gui.main_window import MainWindow, MultiViewManager
from gui.tekla_mdi_workspace import TeklaMdiWorkspace, TeklaViewWindow, TeklaWorkspaceEmptyState
from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.selection_snap_toolbar import TeklaBottomBar


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_v3_version_bump():
    """Verifies that version is correctly bumped to 2026.3.0."""
    assert __version__ == "2026.3.0"
    info = get_version_info()
    assert info["version"] == "2026.3.0"
    assert "2026" in DISPLAY_VERSION


def test_tools_menu_categorized_submenus_and_light_theme(qapp):
    """Verifies that tools_menu has 7 clean submenus with light-theme styling and short labels."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    win = MainWindow()

    menubar = win.menuBar()
    tools_menus = [m for m in menubar.findChildren(QMenu) if m.title() == "Tools"]
    assert len(tools_menus) >= 1, "Tools menu must exist in menu bar"
    tools_menu = tools_menus[0]

    # Verify light theme style applied
    sheet = tools_menu.styleSheet()
    assert "background-color: #ffffff;" in sheet or "#ffffff" in sheet
    assert "color: #0f172a;" in sheet or "#0f172a" in sheet

    # Check for the categorized submenus
    sub_titles = [a.menu().title() for a in tools_menu.actions() if a.menu() is not None]
    assert "Connections & Detailing Components" in sub_titles
    assert "Concrete & Precast Detailing" in sub_titles
    assert "Subsea & Pipeline Systems" in sub_titles
    assert "Offshore & Marine Structures" in sub_titles
    assert "Tanks, Pressure Vessels & Energy" in sub_titles
    assert "Bridges, Towers & Heavy Industrial" in sub_titles
    assert "Fabrication, Nesting & Logistics" in sub_titles

    # Verify each submenu has light-theme styling and clean non-overflowing titles
    sub_menus = [a.menu() for a in tools_menu.actions() if a.menu() is not None]
    for sm in sub_menus:
        assert "#ffffff" in sm.styleSheet(), f"Submenu {sm.title()} must feature light-theme styling"
        for act in sm.actions():
            txt = act.text()
            # Ensure titles don't repeat the long Component / Macro prefix clumsily
            assert not txt.startswith("Subsea Pipeline Pre-Commissioning Acoustic Transponder Skid & Frame")
            assert not txt.startswith("Offshore WTG Monopile Internal Suspended Transformer Deck")

    win.close()


def test_view_menu_has_viewport_restoration_actions(qapp):
    """Verifies that View menu provides 1-click restoration of 3D and 2D views."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    win = MainWindow()

    menubar = win.menuBar()
    view_menus = [m for m in menubar.findChildren(QMenu) if m.title() == "View"]
    assert len(view_menus) >= 1
    view_menu = view_menus[0]

    action_texts = [a.text() for a in view_menu.actions()]
    assert any("New 3D View" in t for t in action_texts)
    assert any("Open 2D Grid Plan View" in t for t in action_texts)
    assert any("Reopen / Restore Default View" in t for t in action_texts)

    win.close()


def test_workspace_empty_state_and_recovery(qapp):
    """Verifies that closing all views triggers empty-state overlay and can be restored cleanly."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    win = MainWindow()
    ws = win.multi_view_mgr.workspace

    # Initially, we have open views
    open_wins = ws.get_open_view_windows()
    assert len(open_wins) >= 1
    assert ws.empty_state_widget.isHidden()

    # Close all open view windows
    for w in list(open_wins):
        w.close()

    assert len(ws.get_open_view_windows()) == 0
    # Empty-state widget should now be visible
    assert not ws.empty_state_widget.isHidden()
    assert isinstance(ws.empty_state_widget, TeklaWorkspaceEmptyState)

    # Click the "Open Default 3D View" button on the overlay
    ws.empty_state_widget.btn_open_3d.click()

    # View should be restored!
    restored_wins = ws.get_open_view_windows()
    assert len(restored_wins) >= 1
    assert any("3d" in w.view_name.lower() for w in restored_wins)
    # Empty-state overlay should be hidden again
    assert ws.empty_state_widget.isHidden()

    win.close()


def test_new_model_restores_viewport_if_closed(qapp):
    """Verifies that _new_model() automatically ensures a clean 3D viewport is open and active."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    win = MainWindow()
    ws = win.multi_view_mgr.workspace

    # Close all views so workspace is empty
    for w in list(ws.get_open_view_windows()):
        w.close()
    assert len(ws.get_open_view_windows()) == 0

    # User initiates New Model
    win._new_model()

    # 3D Viewport must be automatically restored and ready
    open_wins = ws.get_open_view_windows()
    assert len(open_wins) >= 1
    assert win.viewport is not None
    assert len(win.viewport.scene_objects) == 0
    assert "Ready" in win.status_label.text() or "New Model" in win.status_label.text()

    win.close()


def test_open_model_suggests_and_ensures_viewport(qapp):
    """Verifies that loading objects ensures a 3D view is active and fitted to extents."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    win = MainWindow()
    ws = win.multi_view_mgr.workspace

    # Close all views
    for w in list(ws.get_open_view_windows()):
        w.close()
    assert len(ws.get_open_view_windows()) == 0

    # Simulate model loading through ensure_default_3d_view and load_imported_objects
    win_3d = win.multi_view_mgr.ensure_default_3d_view(fit=False)
    win.viewport = win_3d.viewport

    mock_objects = [
        {"id": 1, "type": "COLUMN", "profile": "HEA300", "x1": 0, "y1": 0, "z1": 0, "x2": 0, "y2": 0, "z2": 4000},
        {"id": 2, "type": "BEAM", "profile": "IPE300", "x1": 0, "y1": 0, "z1": 4000, "x2": 6000, "y2": 0, "z2": 4000},
    ]
    cnt = win.viewport.load_imported_objects(mock_objects)
    win.viewport.fit_work_area_to_entire_model()

    assert cnt == 2
    assert len(ws.get_open_view_windows()) >= 1
    assert len(win.viewport.scene_objects) == 2
    assert win.viewport.scene_objects[0]["profile"] == "HEA300"
    assert win.viewport.scene_objects[1]["profile"] == "IPE300"
    assert not ws.empty_state_widget.isVisible()

    win.close()


def test_floating_mini_toolbar_styling_and_ux(qapp):
    """Verifies FloatingMiniToolbar modern UI/UX styling and element controls."""
    fmt = FloatingMiniToolbar()
    fmt.set_theme_mode("dark")
    sheet_dark = fmt.styleSheet()
    assert "rgba(15, 23, 42" in sheet_dark
    assert "btn_mini_delete" in sheet_dark

    fmt.set_theme_mode("light")
    sheet_light = fmt.styleSheet()
    assert "rgba(255, 255, 255" in sheet_light or "#ffffff" in sheet_light

    # Verify element populate
    fmt.set_element({"profile": "HEA300", "material": "S355JR", "class": "2", "dx_offset": 50.0})
    assert fmt.profile_combo.currentText() == "HEA300"
    assert fmt.material_combo.currentText() == "S355JR"
    assert fmt.class_combo.currentText() == "Class 2"
    assert fmt.spin_dx.value() == 50.0

    fmt.close()


def test_selection_snap_toolbar_styling(qapp):
    """Verifies TeklaBottomBar styling and button hover states."""
    bb = TeklaBottomBar()
    bb.set_theme_mode("light")
    assert "QToolButton:hover" in bb.upper_tier.styleSheet()
    assert "border-radius: 4px;" in bb.upper_tier.styleSheet()

    bb.set_theme_mode("dark")
    assert "QToolButton:hover" in bb.upper_tier.styleSheet()
    bb.close()


def test_model_importer_uses_safe_appdata_temp_dir():
    """Verifies that import_tekla_model_folder writes to get_temp_dir() and never crashes on demo_output permissions."""
    from core.version import get_temp_dir, get_output_dir
    temp_dir = get_temp_dir()
    assert temp_dir.exists()
    test_file = temp_dir / "test_write_perm.tmp"
    test_file.write_text("ok", encoding="utf-8")
    assert test_file.read_text(encoding="utf-8") == "ok"
    test_file.unlink()

    out_dir = get_output_dir()
    assert out_dir.exists()

    from export.model_importer import ModelImporter
    importer = ModelImporter()
    import tempfile
    with tempfile.TemporaryDirectory() as dummy_dir:
        res = importer.import_tekla_model_folder(dummy_dir)
        assert isinstance(res, dict)
        assert "objects" in res

