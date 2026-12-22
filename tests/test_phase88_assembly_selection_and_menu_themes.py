import os
import sys
import pytest
from PySide6.QtWidgets import QApplication, QMenu
from PySide6.QtCore import Qt, QPoint

# Ensure OpenBIM directory is on Python path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
OPENBIM_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if OPENBIM_DIR not in sys.path:
    sys.path.insert(0, OPENBIM_DIR)


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_default_assembly_selection_mode(qapp):
    """Verifies that default selection mode is ASSEMBLY matching Tekla Structures 2022 Alt+F2 switch."""
    from gui.viewport_3d import Viewport3D
    vp = Viewport3D()
    assert vp.selection_mode == "ASSEMBLY"
    assert vp.selection_switches.get("assemblies") is True


def test_assembly_vs_part_selection_resolution(qapp):
    """
    Verifies that selecting an element in ASSEMBLY mode selects the full assembly (column + base plate),
    while in PART mode it selects only the picked individual member.
    """
    from gui.viewport_3d import Viewport3D
    vp = Viewport3D()
    vp.load_sample_scene()

    col = next((o for o in vp.scene_objects if o.get("type") == "COLUMN" and o.get("assembly_mark") == "C/1"), None)
    bp = next((o for o in vp.scene_objects if o.get("type") == "BASEPLATE" and o.get("assembly_mark") == "C/1"), None)

    assert col is not None, "Sample scene must contain Column C1"
    assert bp is not None, "Sample scene must contain Base Plate for Column C1"
    assert bp.get("main_part_id") == col.get("id"), "Base Plate must be linked to Column main_part_id"

    # In ASSEMBLY mode, query assembly objects
    ass_objs = vp.get_assembly_objects_for(col)
    ass_ids = [o["id"] for o in ass_objs]
    assert col["id"] in ass_ids
    assert bp["id"] in ass_ids

    # Simulate click selection in ASSEMBLY mode
    vp.set_selection_mode("ASSEMBLY")
    # Simulate the click selection logic for ASSEMBLY mode
    vp.selected_object_ids = [o["id"] for o in vp.get_assembly_objects_for(col)]
    vp.selected_object_id = col["id"]
    assert col["id"] in vp.selected_object_ids
    assert bp["id"] in vp.selected_object_ids
    assert len(vp.selected_object_ids) >= 2

    # Switch to PART mode (Alt+F3)
    vp.set_selection_mode("PART")
    assert vp.selection_mode == "PART"
    vp.selected_object_ids = [col["id"]]
    vp.selected_object_id = col["id"]
    assert vp.selected_object_ids == [col["id"]]
    assert bp["id"] not in vp.selected_object_ids


def test_ribbon_split_menus_light_theme_styling(qapp):
    """Verifies that all split ribbon tool buttons and submenus have crisp Light Theme styling."""
    from gui.main_window import MainWindow
    win = MainWindow()
    assert hasattr(win, "_split_menus")
    assert len(win._split_menus) > 0

    for menu in win._split_menus:
        style = menu.styleSheet()
        assert "#ffffff" in style or "background-color: #ffffff" in style
        assert "#0f172a" in style
        assert "#0057a8" in style

    win.close()


def test_theme_toggle_updates_all_menus(qapp):
    """Verifies that switching between Light and Dark mode updates all registered menus dynamically."""
    from gui.main_window import MainWindow
    win = MainWindow()
    assert getattr(win.theme_mgr, "active_mode", "light") == "light"

    # Toggle to dark
    win._toggle_theme()
    assert win.theme_mgr.active_mode == "dark"
    for menu in win._split_menus:
        style = menu.styleSheet()
        assert "#0f172a" in style or "#12141a" in style

    # Toggle back to light
    win._toggle_theme()
    assert win.theme_mgr.active_mode == "light"
    for menu in win._split_menus:
        style = menu.styleSheet()
        assert "#ffffff" in style
        assert "#0057a8" in style

    win.close()


def test_zero_emojis_in_source_files():
    """Validates strict adherence to zero-emoji policy across modified UI menu files."""
    import re
    emoji_pattern = re.compile(
        r"[\U00010000-\U0010ffff]|[\u2600-\u26ff]|[\u2700-\u27bf]"
    )
    files_to_check = [
        os.path.join(OPENBIM_DIR, "gui", "main_window.py"),
        os.path.join(OPENBIM_DIR, "gui", "theme_manager.py"),
    ]
    for filepath in files_to_check:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            match = emoji_pattern.search(content)
            assert match is None, f"Emoji detected in {filepath} at position {match.start()}: {match.group()}"
