"""
tests/test_model_tree_and_entrance.py

Comprehensive tests for:
- Overhauled dynamic ModelTree browser dock widget
- Entrance right-side direct 1-click import methods
- Dynamic Network & Feed tabs
- Viewport tab layout margins and clearance
"""

import os
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

# Ensure QApplication instance exists for GUI tests
@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_model_tree_population_and_categorization(qapp):
    from gui.model_tree import ModelTree

    tree = ModelTree()
    assert tree is not None

    sample_scene = [
        {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "class": "1", "cx": 0, "cy": 0, "cz": 2000, "visible": True},
        {"id": 2, "name": "COLUMN C2", "type": "COLUMN", "profile": "W14X82", "material": "A992", "class": "1", "cx": 3000, "cy": 0, "cz": 2000, "visible": True},
        {"id": 3, "name": "BEAM B1", "type": "BEAM", "profile": "W16X31", "material": "A992", "class": "2", "cx": 1500, "cy": 0, "cz": 4000, "visible": True},
        {"id": 4, "name": "BASEPLATE PL1", "type": "BASEPLATE", "profile": "PL25*500", "material": "A36", "class": "4", "cx": 0, "cy": 0, "cz": -12.5, "visible": True},
        {"id": 5, "name": "REBAR R1", "type": "REBAR", "profile": "T16", "material": "Fe500", "class": "5", "cx": 0, "cy": 0, "cz": 100, "visible": True},
    ]

    tree.set_tree_display_mode("CATEGORY")
    tree.populate_from_scene(sample_scene, "Test Structure")
    assert "5 elements in model" in tree.stats_label.text()

    # Root item
    root = tree.model.item(0)
    assert root is not None
    assert "Test Structure" in root.text()
    assert root.rowCount() >= 4 # Columns, Beams, Plates, Rebar categories

    # Verify search filter
    tree.filter_tree("W14X82")
    assert tree.proxy_model.rowCount() > 0

    tree.filter_tree("") # Clear filter


def test_model_tree_selection_and_visibility_signals(qapp):
    from gui.model_tree import ModelTree

    tree = ModelTree()
    sample_scene = [
        {"id": 10, "name": "COL 10", "type": "COLUMN", "profile": "W12X53", "visible": True},
        {"id": 20, "name": "BEAM 20", "type": "BEAM", "profile": "W14X22", "visible": True},
    ]
    tree.populate_from_scene(sample_scene)

    # Test select_object
    tree.select_object(10)
    curr = tree.tree_view.currentIndex()
    assert curr.isValid()

    tree.select_object(None)
    assert not tree.tree_view.selectionModel().hasSelection()

    # Test visibility toggle emission
    toggled_records = []
    tree.visibility_toggled.connect(lambda obj_id, vis: toggled_records.append((obj_id, vis)))

    # Find child item for element #10 and uncheck
    root = tree.model.item(0)
    col_cat = root.child(0)
    part_item = col_cat.child(0)
    part_item.setCheckState(Qt.CheckState.Unchecked)

    assert len(toggled_records) > 0
    assert toggled_records[-1] == (10, False)


def test_model_tree_theming(qapp):
    from gui.model_tree import ModelTree
    tree = ModelTree()
    tree.set_theme_mode("dark")
    assert tree._current_theme_mode == "dark"
    tree.set_theme_mode("light")
    assert tree._current_theme_mode == "light"


def test_main_window_multi_view_margins(qapp):
    from gui.main_window import MultiViewManager, MainWindow

    win = MainWindow()
    assert win.ribbon_tabs.minimumHeight() >= 90
    assert win.multi_view_mgr.layout_main.contentsMargins().top() >= 6
    assert win.central_container_layout.contentsMargins().top() >= 4
    assert hasattr(win, "model_tree")


def test_home_screen_direct_import_slots_and_tabs(qapp):
    from gui.home_screen import HomeScreenWindow

    home = HomeScreenWindow()
    # Direct 1-click import methods exist
    assert hasattr(home, "_direct_import_industry_detailing")
    assert hasattr(home, "_direct_import_ifc")
    assert hasattr(home, "_direct_import_cad")
    assert hasattr(home, "_direct_import_step_mesh")
    assert hasattr(home, "_direct_create_blank")

    # Dynamic Network tab elements (hidden by default per user request)
    if not hasattr(home, "conn_table"):
        home._setup_network_tab()
    if not hasattr(home, "feed_input"):
        home._setup_feed_tab()

    assert hasattr(home, "conn_table")
    assert hasattr(home, "net_search_input")
    assert hasattr(home, "_refresh_network_tab")
    assert home.conn_table.rowCount() > 0

    # Search filter on network table
    home._filter_network_table("Administrator")
    # Restore filter
    home._filter_network_table("")

    # Dynamic Feed tab elements
    assert hasattr(home, "feed_input")
    assert hasattr(home, "feed_text")
    assert hasattr(home, "refresh_feed")
