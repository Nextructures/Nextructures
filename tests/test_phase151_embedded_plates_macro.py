"""tests/test_phase151_embedded_plates_macro.py
Verification suite for Embedded Steel Plates & Weld Plate Cages (Macro 100).
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.embed_engine import (
    EmbedPlateEngine,
    EmbedPlateParams,
    embed_plate_engine,
)
from gui.dialogs.embed_plate_dialog import EmbedPlateDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app

def test_embed_plate_headed_studs_generation():
    """Verifies Nelson headed stud grid, head disks, corner snips, and weights."""
    engine = EmbedPlateEngine()
    params = EmbedPlateParams(
        plate_width=250.0,
        plate_length=350.0,
        plate_thickness=20.0,
        anchor_type="HEADED_STUDS",
        stud_diameter=19.0,
        stud_length=150.0,
        grid_count_x=2,
        grid_count_y=3,
        spacing_x=150.0,
        spacing_y=120.0,
        has_corner_snip=True,
        corner_snip=25.0,
    )
    
    res = engine.generate_embed_plate(origin=(1000.0, 1000.0, 200.0), normal=(0.0, 0.0, 1.0), params=params)
    
    assert res["component_id"] == 100
    assert res["component_name"] == "Embedded Plate (100)"
    assert res["dimensions"] == (250.0, 350.0, 20.0)
    assert res["stud_count"] == 6  # 2 x 3
    assert len(res["corner_snips"]) == 4
    
    # Check studs
    studs = res["studs"]
    assert studs[0]["type"] == "HEADED_STUD"
    assert studs[0]["shaft_diameter"] == 19.0
    assert studs[0]["shaft_length"] == 150.0
    assert studs[0]["head_diameter"] == 32.0  # standard for 19mm Nelson stud
    assert studs[0]["head_thickness"] == 10.0
    
    # Tip points inward into concrete (-Z)
    assert studs[0]["tip"][2] == 200.0 - 150.0  # 50.0
    
    # Weight verification
    assert res["plate_weight_kg"] > 10.0  # ~13.5 kg
    assert res["total_weight_kg"] > res["plate_weight_kg"]

def test_embed_plate_rebar_tails_mode():
    """Verifies rebar tail anchors with 90-degree bent hook legs."""
    engine = EmbedPlateEngine()
    params = EmbedPlateParams(
        plate_width=200.0,
        plate_length=200.0,
        plate_thickness=15.0,
        anchor_type="REBAR_TAILS",
        stud_diameter=16.0,
        stud_length=200.0,
        grid_count_x=2,
        grid_count_y=2,
        spacing_x=100.0,
        spacing_y=100.0,
        has_corner_snip=False,
    )
    
    res = engine.generate_embed_plate(params=params)
    assert res["stud_count"] == 4
    assert res["studs"][0]["type"] == "REBAR_TAIL"
    assert res["studs"][0]["diameter"] == 16.0
    assert "hook_tail" in res["studs"][0]
    assert len(res["corner_snips"]) == 0

def test_embed_plate_standard_stud_lookups():
    """Verifies Nelson stud lookup table for 13, 16, 19, 22, 25mm."""
    engine = EmbedPlateEngine()
    for dia, expected_head in [(13.0, 25.0), (16.0, 28.0), (19.0, 32.0), (22.0, 35.0), (25.0, 40.0)]:
        res = engine.generate_embed_plate(params=EmbedPlateParams(stud_diameter=dia, grid_count_x=1, grid_count_y=1))
        assert res["studs"][0]["head_diameter"] == expected_head

def test_embed_plate_dialog_headless(qapp):
    """Verifies EmbedPlateDialog headless initialization and param extraction."""
    dlg = EmbedPlateDialog()
    assert dlg.windowTitle() == "Tekla Structures - Embedded Plate (100)"
    assert dlg.tab_widget.count() == 3
    
    # Modify UI values
    dlg.edit_w.setText("300")
    dlg.edit_l.setText("400")
    dlg.combo_type.setCurrentText("REBAR_TAILS")
    dlg.chk_snip.setChecked(False)
    
    params = dlg._save_to_params()
    assert params.plate_width == 300.0
    assert params.plate_length == 400.0
    assert params.anchor_type == "REBAR_TAILS"
    assert params.has_corner_snip is False

def test_zero_emojis_in_source():
    """Enforces zero emojis in Phase 151 source files."""
    files = [
        "core/embed_engine.py",
        "gui/dialogs/embed_plate_dialog.py",
        "tests/test_phase151_embedded_plates_macro.py",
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
