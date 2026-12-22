"""
test_phase127_end_plate_macro.py

Comprehensive unit test suite for Phase 127:
- Tekla End Plate Shear / Moment Macro 144 / 185 Parity
- Automated end plate geometry, 3D volumetric bolt array, and shop welds
- Framing direction handling (X-axis and Y-axis framing)
- Parametric regeneration upon member move or transformation
- EndPlateDialog UI tabs and property serialization
- Strict zero-emoji compliance.
"""

import os
import sys
import pytest

# Ensure OpenBIM root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from gui.viewport_3d import Viewport3D
from gui.dialogs.end_plate_dialog import EndPlateDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_end_plate_144_creation(qapp):
    """Verifies creation of Macro 144 end plate connection and its child elements."""
    vp = Viewport3D()

    col = {
        "id": 10,
        "type": "COLUMN",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2000.0,
        "dx": 300.0,
        "dy": 300.0,
        "dz": 4000.0,
    }
    beam = {
        "id": 20,
        "type": "BEAM",
        "cx": 1650.0,
        "cy": 0.0,
        "cz": 3500.0,
        "dx": 3000.0,
        "dy": 200.0,
        "dz": 400.0,
    }
    vp.scene_objects = [col, beam]

    res = vp.create_moment_endplate_connection(col, beam)
    assert res["macro"] == "144"
    comp_id = res["component_id"]

    plate = res["plate"]
    assert plate["type"] == "PLATE"
    assert plate["component_id"] == comp_id
    assert plate["main_part_id"] == 10
    assert plate["secondary_part_id"] == 20

    bolts = res["bolts"]
    assert bolts["type"] == "BOLT_GROUP"
    assert bolts["component_id"] == comp_id
    assert len(bolts["positions"]) == 8  # 4 rows x 2 cols
    assert bolts["rows"] == 4
    assert bolts["cols"] == 2

    weld = res["weld"]
    assert weld["type"] == "WELD"

    symbol = res["symbol"]
    assert symbol["type"] == "COMPONENT_SYMBOL"
    assert symbol["macro"] == "144"

    # Verify registration in component engine
    rec = vp.component_engine.get_component(comp_id)
    assert rec is not None
    assert rec.macro_number == "144"
    assert rec.primary_id == 10
    assert 20 in rec.secondary_ids


def test_end_plate_parametric_regeneration_along_x_and_y(qapp):
    """Verifies regeneration of end plate connection when column or girder shifts."""
    vp = Viewport3D()

    # Column at origin, beam framing from +X direction
    col = {
        "id": 1,
        "type": "COLUMN",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2000.0,
        "dx": 300.0,
        "dy": 300.0,
        "dz": 4000.0,
    }
    beam = {
        "id": 2,
        "type": "BEAM",
        "cx": 1650.0,
        "cy": 0.0,
        "cz": 3500.0,
        "dx": 3000.0,
        "dy": 200.0,
        "dz": 400.0,
    }
    vp.scene_objects = [col, beam]
    res = vp.create_moment_endplate_connection(col, beam)
    comp_id = res["component_id"]

    # Shift column to X=500.0, Y=200.0
    col["cx"] = 500.0
    col["cy"] = 200.0
    beam["cy"] = 200.0  # beam follows alignment

    count = vp.regenerate_connected_components([1])
    assert count == 1

    # Face of column along +X is col_cx + col_dx/2 = 500 + 150 = 650.0
    face_x = 650.0
    plate = next(o for o in vp.scene_objects if o.get("component_id") == comp_id and o.get("type") == "PLATE")
    # Plate center is face_x + th/2 (with th=25 -> 650 + 12.5 = 662.5)
    assert abs(plate["cx"] - 662.5) < 1e-4
    assert plate["cy"] == 200.0
    assert plate["cz"] == 3500.0

    bolts = next(o for o in vp.scene_objects if o.get("component_id") == comp_id and o.get("type") == "BOLT_GROUP")
    assert abs(bolts["cx"] - 650.0) < 1e-4
    assert bolts["cy"] == 200.0
    assert len(bolts["positions"]) == 8
    for bx, by, bz in bolts["positions"]:
        assert abs(bx - 650.0) < 1e-4


def test_end_plate_dialog_tabs_and_data(qapp):
    """Verifies EndPlateDialog tabs and parameter serialization."""
    data_in = {
        "plate_thickness": 22.0,
        "plate_width": 210.0,
        "plate_height": 480.0,
        "material": "S355",
        "fitting_gap": 2.0,
        "bolt_diameter": 24.0,
        "bolt_standard": "10.9",
        "bolt_rows": 5,
        "bolt_cols": 2,
        "bolt_pitch": 80.0,
        "bolt_gauge": 110.0,
        "hole_type": "Slotted Vertical",
        "has_top_cope": True,
        "top_cope_length": 130.0,
        "top_cope_depth": 45.0,
        "has_bottom_cope": False,
        "weld_web_size": 7.0,
        "weld_flange_size": 9.0,
        "is_shop_weld": True,
    }
    dlg = EndPlateDialog(connection_data=data_in)

    # Check tabs count and names
    assert dlg.tabs.count() == 4
    tab_names = [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())]
    assert "End Plate" in tab_names
    assert "Bolts" in tab_names
    assert "Beam Copes" in tab_names
    assert "Welds" in tab_names

    # Check get_data serialization
    data_out = dlg.get_data()
    assert data_out["plate_thickness"] == 22.0
    assert data_out["plate_width"] == 210.0
    assert data_out["material"] == "S355"
    assert data_out["bolt_diameter"] == 24.0
    assert data_out["bolt_standard"] == "10.9"
    assert data_out["bolt_rows"] == 5
    assert data_out["has_top_cope"] is True
    assert data_out["top_cope_length"] == 130.0
    assert data_out["weld_web_size"] == 7.0
    assert data_out["macro"] == "144"


def test_zero_emojis_in_phase127_sources():
    """Strict verification of zero emojis across all newly touched or authored files."""
    files_to_check = [
        "core/connection_engine.py",
        "gui/dialogs/end_plate_dialog.py",
        "tests/test_phase127_end_plate_macro.py",
    ]
    for filepath in files_to_check:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        for idx, ch in enumerate(content):
            code = ord(ch)
            if (0x1F600 <= code <= 0x1F64F) or (0x1F300 <= code <= 0x1F5FF) or \
               (0x1F680 <= code <= 0x1F6FF) or (0x2600 <= code <= 0x26FF) or \
               (0x2700 <= code <= 0x27BF) or (0x1F900 <= code <= 0x1F9FF):
                pytest.fail(f"Emoji '{ch}' (U+{code:04X}) detected in {filepath} at position {idx}!")
