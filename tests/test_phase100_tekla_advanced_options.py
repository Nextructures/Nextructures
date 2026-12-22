"""
test_phase100_tekla_advanced_options.py

Unit tests for Phase 100: Tekla Structures Advanced Options System (Ctrl+E & XS_* variables).
Verifies:
- Parsing authentic env_global_default.ini (hundreds of XS_* options).
- Type casting (BOOLEAN, INTEGER, FLOAT, STRING).
- Search query and category filtering.
- options.ini persistence (save/load).
- AdvancedOptionsDialog UI interactive editing.
- MainWindow Ctrl+E shortcut wiring and zero emojis policy.
"""

import os
import pytest
from core.tekla_advanced_options import (
    AdvancedOptionsManager,
    AdvancedOption,
    ENV_GLOBAL_DEFAULT_PATH
)
from gui.dialogs.advanced_options_dialog import AdvancedOptionsDialog
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


@pytest.fixture(autouse=True)
def clean_options_manager():
    AdvancedOptionsManager.reset_instance()
    yield
    AdvancedOptionsManager.reset_instance()


def test_advanced_options_manager_loading():
    """Verifies manager loads authentic env_global_default.ini or core variables."""
    mgr = AdvancedOptionsManager.instance()
    assert len(mgr.options) > 0

    # Verify essential core variables
    assert "XS_AUTOMATIC_NEW_MODEL_NAME" in mgr.options
    assert mgr.get_boolean("XS_AUTOMATIC_NEW_MODEL_NAME") is True

    # Check type getters
    val_bool = mgr.get_boolean("XS_ENABLE_POUR_MANAGEMENT", default=False)
    assert isinstance(val_bool, bool)

    val_str = mgr.get_string("XS_DRAWING_PLOT_FILE_DIRECTORY")
    assert isinstance(val_str, str)
    assert len(val_str) > 0


def test_advanced_options_modification_and_search():
    """Verifies modifying options, tracking is_modified, and search filtering."""
    mgr = AdvancedOptionsManager.instance()

    opt = mgr.options["XS_AUTOMATIC_NEW_MODEL_NAME"]
    assert opt.is_modified is False

    mgr.set_option("XS_AUTOMATIC_NEW_MODEL_NAME", False)
    assert mgr.get_boolean("XS_AUTOMATIC_NEW_MODEL_NAME") is False
    assert opt.is_modified is True

    # Search by variable name substring
    results = mgr.search("AUTOMATIC")
    names = [o.name for o in results]
    assert "XS_AUTOMATIC_NEW_MODEL_NAME" in names

    # Search by category
    draw_results = mgr.search("", category="Drawing Views")
    assert len(draw_results) > 0
    assert all(o.category == "Drawing Views" for o in draw_results)


def test_advanced_options_ini_io(tmp_path):
    """Verifies saving modified variables to options.ini and reading them back."""
    mgr = AdvancedOptionsManager.instance()
    mgr.set_option("XS_COLLECT_MODEL_HISTORY", False)
    mgr.set_option("XS_CUSTOM_TEST_VARIABLE", "Tekla2022Parity")

    ini_out = str(tmp_path / "options.ini")
    mgr.save_options_ini(ini_out, only_modified=True)

    assert os.path.isfile(ini_out)
    with open(ini_out, "r", encoding="utf-8") as f:
        content = f.read()
    assert "XS_COLLECT_MODEL_HISTORY=FALSE" in content
    assert "XS_CUSTOM_TEST_VARIABLE=Tekla2022Parity" in content

    # Reload into a fresh manager
    AdvancedOptionsManager.reset_instance()
    mgr2 = AdvancedOptionsManager.instance()
    mgr2.load_options_ini(ini_out)

    assert mgr2.get_boolean("XS_COLLECT_MODEL_HISTORY") is False
    assert mgr2.get_string("XS_CUSTOM_TEST_VARIABLE") == "Tekla2022Parity"


def test_advanced_options_dialog(qapp, tmp_path):
    """Verifies AdvancedOptionsDialog browsing, editing, and zero emoji compliance."""
    model_dir = str(tmp_path / "ModelOptions")
    os.makedirs(model_dir, exist_ok=True)

    dlg = AdvancedOptionsDialog(model_dir=model_dir)
    assert dlg.list_categories.count() == len(AdvancedOptionsDialog.CATEGORIES)
    assert dlg.table_options.rowCount() > 0

    # Search filtering in dialog
    dlg.txt_search.setText("XS_AUTOMATIC_NEW_MODEL_NAME")
    assert dlg.table_options.rowCount() >= 1

    # Inline editing of value column (col 1)
    dlg.table_options.item(0, 1).setText("FALSE")
    assert dlg.manager.get_boolean("XS_AUTOMATIC_NEW_MODEL_NAME") is False

    # Apply saves options.ini to model_dir
    dlg._on_apply()
    saved_ini = os.path.join(model_dir, "options.ini")
    assert os.path.isfile(saved_ini)

    # Zero emoji check across dialog text
    status_text = dlg.lbl_status.text()
    assert not any(ord(c) > 0x1F000 for c in status_text)


def test_main_window_advanced_options_wiring(qapp, monkeypatch):
    """Verifies MainWindow Ctrl+E shortcut wiring for Advanced Options."""
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "1")
    win = MainWindow()

    assert hasattr(win, "_open_advanced_options_dialog")

    # Verify Ctrl+E is bound in application shortcuts
    shortcuts = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+E" in shortcuts

    # Trigger opening dialog
    win._open_advanced_options_dialog()
    assert hasattr(win, "_last_adv_options_dlg")
    assert isinstance(win._last_adv_options_dlg, AdvancedOptionsDialog)

    win.close()
