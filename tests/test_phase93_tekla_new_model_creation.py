"""
test_phase93_tekla_new_model_creation.py

Phase 93 Verification Suite:
Tekla Structures Native Model Creation (.db1, TeklaStructuresModel.xml, directory structure).
Validates:
1. Native Tekla model directory layout creation: .db1, .ifc, TeklaStructuresModel.xml, options.ini, subdirectories.
2. Default 3D structural grid generation in new .db1.
3. NewModelDialog UI instantiation, templates, and zero-emoji compliance.
4. Loading newly created .db1 into MainWindow workspace.
"""

import os
import sys
import gzip
import re
from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
OPENBIM_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if OPENBIM_DIR not in sys.path:
    sys.path.insert(0, OPENBIM_DIR)

from gui.dialogs.new_model_dialog import NewModelDialog
from gui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    """Ensure QApplication instance is initialized."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_new_model_dialog_create_tekla_model_files(tmp_path):
    """Verifies that create_tekla_model creates authentic Tekla Structures model directory and files."""
    model_name = "Warehouse_2026"
    db1_path = NewModelDialog.create_tekla_model(
        model_name=model_name,
        parent_dir=str(tmp_path),
        template="Steel Detailing",
        user_mode="Single-user"
    )

    folder = Path(db1_path).parent
    assert folder.exists() and folder.is_dir()

    # Core Tekla files
    db1_file = folder / f"{model_name}.db1"
    ifc_file = folder / f"{model_name}.ifc"
    xml_file = folder / "TeklaStructuresModel.xml"
    ini_file = folder / "options.ini"
    log_file = folder / "save_history.log"

    assert db1_file.exists() and db1_file.stat().st_size > 0
    assert ifc_file.exists() and ifc_file.stat().st_size > 0
    assert xml_file.exists() and xml_file.stat().st_size > 0
    assert ini_file.exists() and ini_file.stat().st_size > 0
    assert log_file.exists()

    # Required Tekla subdirectories
    assert (folder / "attributes").is_dir()
    assert (folder / "drawings").is_dir()
    assert (folder / "Analysis").is_dir()
    assert (folder / "DataStorage").is_dir()

    # Verify db1 content is valid gzip compressed text containing headers and grids
    with open(db1_file, "rb") as f:
        decompressed = gzip.decompress(f.read()).decode("latin-1")

    assert "TEKLA_STRUCTURES_MODEL_DB1" in decompressed
    assert model_name in decompressed
    assert "[GRIDS]" in decompressed
    assert "LABEL:1" in decompressed
    assert "LABEL:A" in decompressed
    assert "LABEL:+0.000" in decompressed


def test_new_model_dialog_ui_defaults(qapp):
    """Verifies NewModelDialog UI defaults and zero emoji compliance."""
    dlg = NewModelDialog()
    assert "Steel Detailing" in dlg.cmb_template.currentText()
    assert dlg.cmb_type.currentText() == "Single-user"
    assert "Create" in dlg.btn_create.text()
    assert "Cancel" in dlg.btn_cancel.text()

    # Zero emojis check on dialog text
    labels = [
        dlg.btn_create.text(),
        dlg.btn_cancel.text(),
        dlg.cmb_template.currentText(),
        dlg.cmb_type.currentText(),
    ]
    emoji_pattern = re.compile(
        r"[\U00010000-\U0010ffff]|[\u2600-\u26ff]|[\u2700-\u27bf]"
    )
    for lbl in labels:
        assert len(emoji_pattern.findall(lbl)) == 0, f"Found emoji in dialog label: {lbl}"


def test_main_window_loads_created_db1_model(qapp, tmp_path):
    """Verifies that MainWindow correctly loads the newly created .db1 model and sets up the workspace."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    model_name = "Office_Tower"
    db1_path = NewModelDialog.create_tekla_model(
        model_name=model_name,
        parent_dir=str(tmp_path),
        template="Steel Detailing"
    )

    win = MainWindow()
    try:
        win._new_model(created_db1_path=db1_path, interactive=False)

        assert win.current_filepath == db1_path
        assert model_name in win.windowTitle()
        assert model_name in win.status_label.text()
        assert len(win.viewport.grid_system) >= 7
    finally:
        win.close()


def test_new_model_dialog_zero_emojis():
    """Verifies that new_model_dialog.py has zero emojis."""
    dlg_file = os.path.join(OPENBIM_DIR, "gui", "dialogs", "new_model_dialog.py")
    with open(dlg_file, "r", encoding="utf-8") as f:
        content = f.read()

    emoji_pattern = re.compile(
        r"[\U00010000-\U0010ffff]|[\u2600-\u26ff]|[\u2700-\u27bf]"
    )
    matches = emoji_pattern.findall(content)
    assert len(matches) == 0, f"Found unexpected emojis in new_model_dialog.py: {matches}"
