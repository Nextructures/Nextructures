"""
test_phase126_base_plate_macro.py

Comprehensive unit test suite for Phase 126:
- Tekla Base Plate Macro 1042 and Heavy Base Plate Macro 1004 Parity
- Parametric sizing from column section + edge distance
- Anchor rod bolt groups (J/L hooked rods, embedment, leveling nuts)
- Non-shrink grout pad and welded bottom shear lug
- Parametric column stiffener plates
- Real-time geometric regeneration upon column relocation
- HeavyBasePlateDialog UI tabs and property serialization
- Strict zero-emoji compliance.
"""

import os
import sys
import pytest

# Ensure OpenBIM root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from core.connection_engine import ComponentEngine
from gui.viewport_3d import Viewport3D
from gui.dialogs.heavy_base_plate_dialog import HeavyBasePlateDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_base_plate_1042_creation(qapp):
    """Verifies standard Macro 1042 base plate connection generation."""
    vp = Viewport3D()
    col = {
        "id": 101,
        "type": "COLUMN",
        "name": "C101",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2000.0,
        "dx": 300.0,
        "dy": 300.0,
        "dz": 4000.0,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (0.0, 0.0, 4000.0),
    }
    vp.scene_objects = [col]
    res = vp.create_base_plate_connection(col)

    assert res["macro"] == "1042"
    comp_id = res["component_id"]

    # Verify Base Plate
    plate = res["plate"]
    assert plate["type"] == "PLATE"
    assert plate["component_id"] == comp_id
    assert plate["main_part_id"] == 101
    assert plate["dx"] >= 420.0  # col_dx + 120
    assert plate["dy"] >= 420.0  # col_dy + 120

    # Verify Anchor Bolts
    bolts = res["bolts"]
    assert bolts["type"] == "BOLT_GROUP"
    assert bolts["component_id"] == comp_id
    assert len(bolts["positions"]) == 4

    # Verify Welds and Symbol
    assert res["weld"]["type"] == "WELD"
    assert res["symbol"]["type"] == "COMPONENT_SYMBOL"
    assert res["symbol"]["macro"] == "1042"

    # Verify component registered in engine
    rec = vp.component_engine.get_component(comp_id)
    assert rec is not None
    assert rec.macro_number == "1042"
    assert rec.primary_id == 101


def test_heavy_base_plate_1004_creation_with_stiffeners(qapp):
    """Verifies Heavy Base Plate Macro 1004 with grout pad, anchor rods, shear lug, and stiffeners."""
    vp = Viewport3D()
    col = {
        "id": 201,
        "type": "COLUMN",
        "name": "HEAVY_COL",
        "cx": 1000.0,
        "cy": 1000.0,
        "cz": 2500.0,
        "dx": 400.0,
        "dy": 400.0,
        "dz": 5000.0,
        "start_point": (1000.0, 1000.0, 0.0),
        "end_point": (1000.0, 1000.0, 5000.0),
    }
    vp.scene_objects = [col]

    params = {
        "plate_thickness": 40.0,
        "plate_width": 600.0,
        "plate_length": 600.0,
        "grout_thickness": 50.0,
        "anchor_rod_diameter": 36.0,
        "anchor_embedment_length": 700.0,
        "anchor_rows": 3,
        "anchor_cols": 2,
        "has_leveling_nuts": True,
        "has_shear_lug": True,
        "shear_lug_depth": 120.0,
        "has_stiffeners": True,
        "stiffener_thickness": 16.0,
        "stiffener_height": 250.0,
        "stiffener_width": 140.0,
    }

    res = vp.create_heavy_base_plate_connection(col, params)
    comp_id = res["component_id"]

    assert res["macro"] == "1004"
    assert res["base_plate"]["dx"] == 600.0
    assert res["base_plate"]["dy"] == 600.0
    assert res["base_plate"]["dz"] == 40.0

    # Verify Grout
    assert res["grout"]["type"] == "GROUT"
    assert res["grout"]["dz"] == 50.0
    assert res["grout"]["dx"] == 660.0  # plate_w + 60

    # Verify Anchor Rods
    anchors = res["anchor_rods"]
    assert anchors["subtype"] == "ANCHOR_ROD"
    assert anchors["diameter"] == 36.0
    assert anchors["embedment_length"] == 700.0
    assert anchors["rows"] == 3
    assert anchors["cols"] == 2
    assert len(anchors["relative_positions"]) == 6

    # Verify Shear Lug
    lug = res["shear_lug"]
    assert lug is not None
    assert lug["shear_lug_depth"] == 120.0

    # Verify Stiffeners
    stiffeners = [o for o in res["objects"] if o.get("subtype") == "STIFFENER"]
    assert len(stiffeners) == 2
    for s in stiffeners:
        assert s["stiffener_thickness"] == 16.0
        assert s["stiffener_height"] == 250.0
        assert s["stiffener_width"] == 140.0


def test_heavy_base_plate_regeneration(qapp):
    """Verifies complete parametric regeneration of 1004 child elements when column is transformed."""
    vp = Viewport3D()
    col = {
        "id": 301,
        "type": "COLUMN",
        "name": "C301",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2000.0,
        "dx": 350.0,
        "dy": 350.0,
        "dz": 4000.0,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (0.0, 0.0, 4000.0),
    }
    vp.scene_objects = [col]

    params = {
        "plate_thickness": 35.0,
        "plate_width": 550.0,
        "plate_length": 550.0,
        "grout_thickness": 40.0,
        "has_shear_lug": True,
        "shear_lug_depth": 100.0,
        "has_stiffeners": True,
        "stiffener_height": 220.0,
    }
    res = vp.create_heavy_base_plate_connection(col, params)
    comp_id = res["component_id"]

    # Transform column: move center to (2000, 3000) and change height to 6000 (base is cz - dz/2 = 3000 - 3000 = 0.0)
    col["cx"] = 2000.0
    col["cy"] = 3000.0
    col["cz"] = 3000.0
    col["dz"] = 6000.0

    count = vp.regenerate_connected_components([301])
    assert count == 1

    # Base is at Z=0.0
    # Plate: cz = base_z - t_plate / 2 = 0.0 - 17.5 = -17.5
    plate = next(o for o in vp.scene_objects if o.get("component_id") == comp_id and o.get("type") == "PLATE" and o.get("subtype") != "STIFFENER" and not o.get("shear_lug_depth"))
    assert plate["cx"] == 2000.0
    assert plate["cy"] == 3000.0
    assert plate["cz"] == -17.5

    # Grout: cz = base_z - t_plate - t_grout / 2 = 0 - 35 - 20 = -55.0
    grout = next(o for o in vp.scene_objects if o.get("component_id") == comp_id and o.get("type") == "GROUT")
    assert grout["cx"] == 2000.0
    assert grout["cy"] == 3000.0
    assert grout["cz"] == -55.0

    # Shear Lug: cz = base_z - t_plate - t_grout - lug_depth / 2 = 0 - 35 - 40 - 50 = -125.0
    lug = next(o for o in vp.scene_objects if o.get("component_id") == comp_id and o.get("shear_lug_depth"))
    assert lug["cx"] == 2000.0
    assert lug["cy"] == 3000.0
    assert lug["cz"] == -125.0

    # Stiffeners: cz = base_z + stiff_h / 2 = 0 + 110.0 = 110.0
    stiffeners = [o for o in vp.scene_objects if o.get("component_id") == comp_id and o.get("subtype") == "STIFFENER"]
    assert len(stiffeners) == 2
    for s in stiffeners:
        assert s["cz"] == 110.0
        assert s["cy"] == 3000.0


def test_heavy_base_plate_dialog_tabs_and_data(qapp):
    """Verifies HeavyBasePlateDialog has all Tekla 2022 tabs and serializes data accurately."""
    data_in = {
        "plate_width": 520.0,
        "plate_length": 520.0,
        "plate_thickness": 32.0,
        "material": "S355",
        "grout_thickness": 45.0,
        "anchor_rod_diameter": 30.0,
        "anchor_embedment_length": 650.0,
        "anchor_rows": 2,
        "anchor_cols": 2,
        "has_leveling_nuts": True,
        "has_shear_lug": True,
        "shear_lug_depth": 110.0,
        "has_stiffeners": True,
        "stiffener_thickness": 14.0,
        "stiffener_height": 210.0,
        "weld_flange_size": 9.0,
        "weld_web_size": 7.0,
        "is_shop_weld": True,
    }
    dlg = HeavyBasePlateDialog(baseplate_data=data_in)

    # Check tab count (Base Plate & Grout, Anchor Rods, Shear Lug, Stiffeners, Welds)
    assert dlg.tabs.count() == 5
    tab_names = [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())]
    assert "Base Plate & Grout" in tab_names
    assert "Anchor Rods" in tab_names
    assert "Shear Lug" in tab_names
    assert "Stiffeners" in tab_names
    assert "Welds" in tab_names

    # Check get_data returns matching values
    data_out = dlg.get_data()
    assert data_out["plate_width"] == 520.0
    assert data_out["material"] == "S355"
    assert data_out["has_stiffeners"] is True
    assert data_out["stiffener_thickness"] == 14.0
    assert data_out["weld_flange_size"] == 9.0
    assert data_out["is_shop_weld"] is True
    assert data_out["macro"] == "1004"


def test_zero_emojis_in_phase126_sources():
    """Strict verification of zero emojis across all newly touched or authored files."""
    files_to_check = [
        "core/connection_engine.py",
        "gui/dialogs/heavy_base_plate_dialog.py",
        "tests/test_phase126_base_plate_macro.py",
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
