"""tests/test_phase150_column_shoe_anchor_studs.py
Verification suite for Precast Column Shoe & Foundation Anchor Studs (Macro 82).
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.column_shoe_engine import (
    ColumnShoeEngine,
    ColumnShoeParams,
    column_shoe_engine,
)
from gui.dialogs.column_shoe_dialog import ColumnShoeDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app

def test_column_shoe_standard_generation():
    """Verifies 4-corner shoes, recess pockets, anchor bolts, and grout pad."""
    engine = ColumnShoeEngine()
    col_pos = (5000.0, 5000.0, 0.0)
    col_size = (500.0, 500.0)
    
    params = ColumnShoeParams(
        shoe_model="HPK24",
        recess_width=140.0,
        recess_depth=140.0,
        recess_height=260.0,
        grout_thickness=50.0,
        anchor_embedment=550.0,
        has_shear_key=True,
    )
    
    res = engine.generate_column_shoes(col_pos, col_size, params)
    
    assert res["component_id"] == 82
    assert res["component_name"] == "Column Shoe Detail (82)"
    assert res["shoe_model"] == "HPK24"
    assert len(res["shoes"]) == 4
    assert len(res["recess_pockets"]) == 4
    assert len(res["anchor_bolts"]) == 4
    
    # Check corner symmetry
    pockets = res["recess_pockets"]
    assert pockets[0]["width"] == 140.0
    assert pockets[0]["height"] == 260.0
    
    # Check anchor bolts
    anchors = res["anchor_bolts"]
    assert anchors[0]["diameter"] == 24.0
    assert anchors[0]["embedment_length"] == 550.0
    assert anchors[0]["bottom"][2] == -600.0  # 0 - 50 (grout) - 550 (embed)
    
    # Grout pad
    grout = res["grout_pad"]
    assert grout["width"] == 600.0  # 500 + 100
    assert grout["depth"] == 600.0
    assert grout["thickness"] == 50.0
    assert grout["volume_m3"] > 0.01

def test_column_shoe_preset_models():
    """Verifies standard catalog presets (HPK20, HPK30, HPK36)."""
    engine = ColumnShoeEngine()
    col_pos = (0.0, 0.0, 0.0)
    col_size = (600.0, 600.0)
    
    # Test HPK36
    res36 = engine.generate_column_shoes(col_pos, col_size, ColumnShoeParams(shoe_model="HPK36"))
    assert res36["anchor_bolts"][0]["diameter"] == 36.0
    assert res36["shoes"][0]["plate_thickness"] == 40.0
    assert res36["anchor_bolts"][0]["embedment_length"] == 850.0

    # Test HPK30
    res30 = engine.generate_column_shoes(col_pos, col_size, ColumnShoeParams(shoe_model="HPK30"))
    assert res30["anchor_bolts"][0]["diameter"] == 30.0
    assert res30["shoes"][0]["plate_thickness"] == 35.0

def test_column_shoe_shear_key():
    """Verifies central shear key geometry below grout line."""
    engine = ColumnShoeEngine()
    col_pos = (1000.0, 1000.0, 0.0)
    col_size = (400.0, 400.0)
    
    res = engine.generate_column_shoes(
        col_pos,
        col_size,
        ColumnShoeParams(has_shear_key=True, shear_key_size=(160.0, 160.0, 120.0), grout_thickness=60.0)
    )
    sk = res["shear_key"]
    assert sk is not None
    assert sk["dimensions"] == (160.0, 160.0, 120.0)
    # Center Z: 0 - 60 (grout) - 60 (half key) = -120.0
    assert sk["center"][2] == -120.0

def test_column_shoe_dialog_headless(qapp):
    """Verifies ColumnShoeDialog headless initialization and param extraction."""
    dlg = ColumnShoeDialog()
    assert dlg.windowTitle() == "Tekla Structures - Column Shoe Detail (82)"
    assert dlg.tab_widget.count() == 3
    
    # Modify UI values
    dlg.combo_model.setCurrentText("HPK30")
    dlg.edit_grout.setText("60")
    dlg.chk_shear_key.setChecked(False)
    
    params = dlg._save_to_params()
    assert params.shoe_model == "HPK30"
    assert params.grout_thickness == 60.0
    assert params.has_shear_key is False

def test_zero_emojis_in_source():
    """Enforces zero emojis in Phase 150 source files."""
    files = [
        "core/column_shoe_engine.py",
        "gui/dialogs/column_shoe_dialog.py",
        "tests/test_phase150_column_shoe_anchor_studs.py",
    ]
    for rel_path in files:
        full_path = os.path.join(os.path.dirname(__file__), "..", rel_path)
        with open(full_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {rel_path} line {line_no}: {ch!r} (U+{code:04X})"
                    )
