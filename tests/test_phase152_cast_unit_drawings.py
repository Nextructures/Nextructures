"""tests/test_phase152_cast_unit_drawings.py
Verification suite for Automated Cast Unit Drawing Generation with Dimension Layout Rules.
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.cast_unit_drawing_engine import (
    CastUnitDrawingEngine,
    CastUnitDrawingSettings,
    cast_unit_drawing_engine,
)
from gui.dialogs.cast_unit_drawing_dialog import CastUnitDrawingDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app

def test_cast_unit_drawing_generation_views_and_takeoff():
    """Verifies Cast Unit drawing generation, 3-view projections, weights, and crane COG."""
    engine = CastUnitDrawingEngine()
    cast_data = {
        "mark": "[C-101]",
        "name": "Precast Column",
        "concrete_grade": "C40/50",
        "bounds": (0.0, 0.0, 0.0, 6000.0, 400.0, 500.0), # 6m column
        "embeds": [
            {"name": "Base Shoe HPK24", "center": (200.0, 200.0, 50.0), "weight_kg": 25.0},
            {"name": "Corbel Plate", "center": (4500.0, 200.0, 450.0), "weight_kg": 35.0},
        ],
        "rebars": [
            {"size": "T20", "weight_kg": 180.0},
            {"size": "T10", "weight_kg": 65.0},
        ],
    }
    
    settings = CastUnitDrawingSettings(
        sheet_size="A1",
        drawing_scale="1:20",
        include_front_view=True,
        include_top_view=True,
        include_bottom_view=True,
    )
    
    res = engine.generate_cast_unit_drawing(cast_data, settings)
    
    assert res["drawing_type"] == "CAST_UNIT_DRAWING"
    assert res["type_code"] == "C"
    assert res["mark"] == "[C-101]"
    assert res["scale"] == "1:20"
    assert len(res["views"]) == 3
    
    # Takeoff verification
    takeoff = res["takeoff"]
    assert takeoff["concrete_volume_m3"] == 1.2  # 6.0 x 0.4 x 0.5 = 1.2 m3
    assert takeoff["concrete_weight_kg"] == 1.2 * 2450.0  # 2940.0 kg
    assert takeoff["embed_steel_weight_kg"] == 60.0  # 25 + 35
    assert takeoff["rebar_weight_kg"] == 245.0  # 180 + 65
    assert takeoff["gross_weight_kg"] == 2940.0 + 60.0 + 245.0  # 3245.0 kg
    assert takeoff["cog"] == (3000.0, 200.0, 250.0)

def test_cast_unit_associative_dimensions():
    """Verifies outer bounding dimensions and embed location dimension chains."""
    engine = CastUnitDrawingEngine()
    cast_data = {
        "mark": "[W-201]",
        "bounds": (0.0, 0.0, 0.0, 5000.0, 200.0, 3000.0),
        "embeds": [
            {"center": (1200.0, 100.0, 1500.0)},
            {"center": (3800.0, 100.0, 1500.0)},
        ],
    }
    
    res = engine.generate_cast_unit_drawing(cast_data)
    front_view = next(v for v in res["views"] if v["view_name"] == "Front View")
    dim_chains = front_view["dimension_chains"]
    
    # Should have overall length, overall depth, and embed location chain
    assert len(dim_chains) >= 2
    types = [d["type"] for d in dim_chains]
    assert "OVERALL" in types
    assert "EMBED_LOCATIONS" in types
    
    embed_chain = next(d for d in dim_chains if d["type"] == "EMBED_LOCATIONS")
    assert 1200.0 in embed_chain["points"]
    assert 3800.0 in embed_chain["points"]

def test_cast_unit_scale_and_sheet_sizing():
    """Verifies different drawing scales and sheet size settings."""
    engine = CastUnitDrawingEngine()
    cast_data = {"bounds": (0.0, 0.0, 0.0, 4000.0, 300.0, 400.0)}
    
    res10 = engine.generate_cast_unit_drawing(cast_data, CastUnitDrawingSettings(drawing_scale="1:10"))
    res50 = engine.generate_cast_unit_drawing(cast_data, CastUnitDrawingSettings(drawing_scale="1:50"))
    
    v10 = res10["views"][0]["bbox_2d"]
    v50 = res50["views"][0]["bbox_2d"]
    # 1:10 bounding box width should be 5x larger than 1:50
    assert pytest.approx(v10[2] / v50[2], rel=1e-3) == 5.0

def test_cast_unit_drawing_dialog_headless(qapp):
    """Verifies CastUnitDrawingDialog headless initialization and settings capture."""
    dlg = CastUnitDrawingDialog()
    assert dlg.windowTitle() == "Tekla Structures - Cast Unit Drawing Properties (C)"
    assert dlg.tab_widget.count() == 3
    
    # Modify settings in UI
    dlg.chk_bot.setChecked(False)
    dlg.chk_rebars.setChecked(False)
    dlg.combo_scale.setCurrentText("1:25")
    dlg.combo_sheet.setCurrentText("A2")
    
    s = dlg._save_to_settings()
    assert s.include_bottom_view is False
    assert s.dimension_rebars is False
    assert s.drawing_scale == "1:25"
    assert s.sheet_size == "A2"

def test_zero_emojis_in_source():
    """Enforces zero emojis in Phase 152 source files."""
    files = [
        "core/cast_unit_drawing_engine.py",
        "gui/dialogs/cast_unit_drawing_dialog.py",
        "tests/test_phase152_cast_unit_drawings.py",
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
