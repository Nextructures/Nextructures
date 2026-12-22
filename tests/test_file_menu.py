"""
tests/test_file_menu.py

Comprehensive tests for:
- Tekla-style 'File' Application Button in Ribbon corner
- Backstage File Menu with New, Open, Recent, Save, Save As, Import, Export, Project Properties, Close, Exit
- Global File Hotkeys (Ctrl+N, Ctrl+O, Ctrl+S, Ctrl+Shift+S)
- Background Autosave Timer
- Project Properties Dialog instantiation and data exchange
"""

import pytest
from PySide6.QtWidgets import QApplication, QToolButton, QMenu
from PySide6.QtCore import Qt


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_file_application_button_and_backstage_menu(qapp):
    """Verifies that the File button exists in the ribbon and has the complete menu hierarchy."""
    from gui.main_window import MainWindow

    win = MainWindow()

    # 1. File button exists on ribbon
    assert hasattr(win, "btn_file_app")
    assert isinstance(win.btn_file_app, QToolButton)
    assert win.btn_file_app.text().strip() == "File"
    assert win.btn_file_app.popupMode() == QToolButton.InstantPopup

    # 2. Backstage menu attached
    menu = win.btn_file_app.menu()
    assert menu is not None
    assert isinstance(menu, QMenu)

    action_texts = [a.text() for a in menu.actions() if not a.isSeparator()]
    
    # Core actions
    assert any("New Model" in t for t in action_texts)
    assert any("Open Model" in t for t in action_texts)
    assert any("Recent Models" in t for t in action_texts)
    assert any("Save" in t for t in action_texts)
    assert any("Save As" in t for t in action_texts)
    assert any("Import" in t for t in action_texts)
    assert any("Export" in t for t in action_texts)
    assert any("Project Properties" in t for t in action_texts)
    assert any("Close Model" in t for t in action_texts)
    assert any("Exit" in t for t in action_texts)

    # 3. Import submenu
    import_action = next((a for a in menu.actions() if a.text() == "Import"), None)
    assert import_action is not None
    import_sub = import_action.menu()
    assert import_sub is not None
    import_texts = [a.text() for a in import_sub.actions() if not a.isSeparator()]
    assert any("IFC Model" in t for t in import_texts)
    assert any("Tekla Model Folder" in t for t in import_texts)
    assert any("CAD Drawing" in t for t in import_texts)
    assert any("3D Geometry" in t for t in import_texts)
    assert any("Reference Model" in t for t in import_texts)

    # 4. Export submenu
    export_action = next((a for a in menu.actions() if a.text() == "Export"), None)
    assert export_action is not None
    export_sub = export_action.menu()
    assert export_sub is not None
    export_texts = [a.text() for a in export_sub.actions() if not a.isSeparator()]
    assert any("IFC4 Model" in t for t in export_texts)
    assert any("DSTV NC1" in t for t in export_texts)
    assert any("DXF Plate Burn Contours" in t for t in export_texts)
    assert any("KISS MIS/ERP" in t for t in export_texts)
    assert any("GA Plan PDF" in t for t in export_texts)
    assert any("BOM Report" in t for t in export_texts)
    assert any("Material Takeoff" in t for t in export_texts)


def test_global_file_shortcuts(qapp):
    """Verifies that Ctrl+N, Ctrl+O, Ctrl+S, and Ctrl+Shift+S are registered as global shortcuts."""
    from gui.main_window import MainWindow

    win = MainWindow()
    registered_keys = [sc.key().toString() for sc in win._app_shortcuts]

    assert "Ctrl+N" in registered_keys
    assert "Ctrl+O" in registered_keys
    assert "Ctrl+S" in registered_keys
    assert "Ctrl+Shift+S" in registered_keys


def test_autosave_timer_and_callback(qapp):
    """Verifies that autosave timer is initialized and runs without errors."""
    from gui.main_window import MainWindow

    win = MainWindow()
    assert hasattr(win, "_autosave_timer")
    assert win._autosave_timer.isActive()
    assert win._autosave_timer.interval() == 5 * 60 * 1000

    # Test running autosave with dummy elements
    win.viewport.scene_objects = [
        {"id": 1, "name": "C1", "type": "COLUMN", "profile": "W14X82", "cx": 0, "cy": 0, "cz": 0, "material": "A992"}
    ]
    win._run_autosave()
    assert "Autosave" in win.log_console.toPlainText()


def test_project_properties_dialog(qapp):
    """Verifies ProjectPropertiesDialog initialization, field editing, and get/set roundtrip."""
    from gui.dialogs.project_properties_dialog import ProjectPropertiesDialog

    dlg = ProjectPropertiesDialog()
    assert dlg.windowTitle() == "Project Properties"

    initial_data = {
        "project_name": "Highrise Tower Phase 2",
        "job_number": "PRJ-2026-904",
        "engineer": "Jane Doe, PE",
        "client": "Universal Structures Corp",
        "revision": "Rev C",
        "phase": "Phase 2",
        "north_angle": 45.5,
        "units": "Metric (mm)",
        "notes": "Primary structural steel frame and composite deck specifications.",
    }

    dlg.set_properties(initial_data)
    props = dlg.get_properties()

    assert props["project_name"] == "Highrise Tower Phase 2"
    assert props["job_number"] == "PRJ-2026-904"
    assert props["engineer"] == "Jane Doe, PE"
    assert props["client"] == "Universal Structures Corp"
    assert props["revision"] == "Rev C"
    assert props["phase"] == "Phase 2"
    assert abs(props["north_angle"] - 45.5) < 1e-4
    assert props["units"] == "Metric (mm)"
    assert "Primary structural steel" in props["notes"]


def test_recent_models_population(qapp):
    """Verifies that the Recent Models dynamic menu populates without crashing."""
    from gui.main_window import MainWindow

    win = MainWindow()
    dummy_menu = QMenu()
    win._populate_recent_models_menu(dummy_menu)
    assert len(dummy_menu.actions()) >= 1
