"""tests/test_phase149_precast_wall_corbel_macro.py
Verification suite for Precast Concrete Wall Joints & Corbel Macro (Macro 14).
Adheres strictly to the Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.precast_connection_engine import (
    PrecastConnectionEngine,
    PrecastWallJointParams,
    ConcreteCorbelParams,
    precast_connection_engine,
)
from gui.dialogs.precast_corbel_dialog import PrecastCorbelDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app

def test_precast_wall_vertical_joint_generation():
    """Verifies vertical precast wall panel joint, dowels, and loop boxes."""
    engine = PrecastConnectionEngine()
    # Two wall panels with a 20mm vertical gap at X=3000
    w1_bounds = (0.0, 0.0, 0.0, 2990.0, 200.0, 3000.0)
    w2_bounds = (3010.0, 0.0, 0.0, 6000.0, 200.0, 3000.0)
    
    params = PrecastWallJointParams(
        joint_type="vertical",
        joint_width=20.0,
        dowel_diameter=16.0,
        dowel_spacing=500.0,
        has_loop_wire_boxes=True,
        loop_box_spacing=600.0,
    )
    
    res = engine.generate_wall_joint(w1_bounds, w2_bounds, params)
    assert res["type"] == "PRECAST_WALL_JOINT"
    assert res["orientation"] == "VERTICAL"
    assert res["joint_width"] == 20.0
    assert res["length"] == 3000.0
    assert res["grout_volume_m3"] > 0.01  # 20mm x 200mm x 3000mm = 0.012 m3
    assert len(res["dowels"]) >= 5
    assert len(res["loop_boxes"]) >= 4
    assert res["sealant_strip"]["depth"] == 15.0

def test_precast_wall_horizontal_joint_generation():
    """Verifies horizontal precast stacked wall joint and shims."""
    engine = PrecastConnectionEngine()
    # Bottom wall Z=0..3000, Top wall Z=3020..6000
    w1_bounds = (0.0, 0.0, 0.0, 4000.0, 200.0, 3000.0)
    w2_bounds = (0.0, 0.0, 3020.0, 4000.0, 200.0, 6000.0)
    
    params = PrecastWallJointParams(
        joint_type="horizontal",
        joint_width=20.0,
        dowel_spacing=600.0,
    )
    
    res = engine.generate_wall_joint(w1_bounds, w2_bounds, params)
    assert res["type"] == "PRECAST_WALL_JOINT"
    assert res["orientation"] == "HORIZONTAL"
    assert res["length"] == 4000.0
    assert len(res["dowels"]) >= 5
    assert len(res["shims"]) == 2

def test_concrete_corbel_macro_14_regeneration():
    """Verifies Concrete Corbel Macro (Macro 14) geometry, pad, dowels and reinforcement."""
    engine = PrecastConnectionEngine()
    col_pos = (2000.0, 2000.0, 0.0)
    col_size = (400.0, 400.0)
    elevation = 3200.0
    
    params = ConcreteCorbelParams(
        corbel_width=350.0,
        cantilever_length=400.0,
        depth_at_column=600.0,
        depth_at_end=350.0,
        has_bearing_pad=True,
        pad_length=200.0,
        pad_width=300.0,
        pad_thickness=20.0,
        has_anchor_dowels=True,
        dowel_count=2,
        tie_count=4,
    )
    
    res = engine.generate_corbel(
        column_pos=col_pos,
        column_size=col_size,
        corbel_elevation=elevation,
        face_direction=(1.0, 0.0),
        params=params,
    )
    
    assert res["component_id"] == 14
    assert res["component_name"] == "Concrete Corbel (14)"
    assert res["face_point"][0] == 2200.0  # col_x (2000) + col_w/2 (200)
    assert res["outer_point"][0] == 2600.0  # face_x (2200) + cantilever (400)
    assert res["cantilever_length"] == 400.0
    assert res["width"] == 350.0
    assert res["depth_column"] == 600.0
    assert res["depth_end"] == 350.0
    assert res["volume_m3"] > 0.05
    assert res["concrete_weight_kg"] > 100.0
    
    # Bearing Pad verification
    pad = res["bearing_pad"]
    assert pad is not None
    assert pad["length"] == 200.0
    assert pad["width"] == 300.0
    assert pad["thickness"] == 20.0
    assert pad["center"][2] == 3210.0  # elevation + pad_thickness / 2
    
    # Dowels & Stirrups
    assert len(res["anchor_dowels"]) == 2
    assert len(res["stirrups"]) == 4
    assert len(res["main_bars"]) >= 1

def test_precast_corbel_dialog_headless(qapp):
    """Verifies PrecastCorbelDialog headless initialization and param extraction."""
    dlg = PrecastCorbelDialog()
    assert dlg.windowTitle() == "Tekla Structures - Concrete Corbel (14)"
    assert dlg.tab_widget.count() == 4
    
    # Modify values in UI
    dlg.edit_length.setText("450")
    dlg.edit_width.setText("380")
    dlg.chk_pad.setChecked(False)
    
    params = dlg._save_to_params()
    assert params.cantilever_length == 450.0
    assert params.corbel_width == 380.0
    assert params.has_bearing_pad is False

def test_zero_emojis_in_source():
    """Enforces zero emojis in Phase 149 source files."""
    files = [
        "core/precast_connection_engine.py",
        "gui/dialogs/precast_corbel_dialog.py",
        "tests/test_phase149_precast_wall_corbel_macro.py",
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
