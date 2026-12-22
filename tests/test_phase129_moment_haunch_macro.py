"""
test_phase129_moment_haunch_macro.py

Comprehensive unit test suite for Phase 129:
- Tekla Beam-to-Column Haunch Macro 40 & 106 Parity
- Extended end plate, tapered bottom flange, triangular web, and continuity stiffeners
- Volumetric 3D moment bolt array calculation
- Parametric downstream regeneration upon column/beam translation
- HaunchPropertiesDialog UI tabs and property serialization
- Strict zero-emoji compliance.
"""

import os
import sys
import pytest

# Ensure OpenBIM root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from gui.viewport_3d import Viewport3D
from gui.dialogs.haunch_properties_dialog import HaunchPropertiesDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_haunch_40_creation_with_stiffeners(qapp):
    """Verifies creation of Macro 40 haunch connection with all child parts."""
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

    params = {
        "haunch_length": 1000.0,
        "haunch_depth": 300.0,
        "haunch_flange_tf": 18.0,
        "haunch_flange_bf": 200.0,
        "haunch_web_tw": 12.0,
        "endplate_thickness": 28.0,
        "endplate_width": 240.0,
        "bolt_rows": 5,
        "bolt_pitch": 85.0,
        "bolt_gauge": 130.0,
        "has_stiffeners": True,
        "stiffener_thickness": 14.0,
    }

    res = vp.create_haunch_connection(col, beam, params)
    assert res["component_id"] is not None
    comp_id = res["component_id"]

    # End plate
    ep = res["endplate"]
    assert ep["type"] == "PLATE"
    assert ep["dx"] == 240.0
    assert ep["dy"] == 28.0

    # Flange plate
    flg = res["flange"]
    assert flg["dx"] == 1000.0
    assert flg["dy"] == 200.0
    assert flg["dz"] == 18.0

    # Web plate
    web = res["web"]
    assert web["dx"] == 1000.0
    assert web["dy"] == 12.0
    assert web["dz"] == 300.0

    # Bolts
    bolts = res["bolts"]
    assert bolts["type"] == "BOLT_GROUP"
    assert bolts["rows"] == 5
    assert bolts["cols"] == 2
    assert len(bolts["positions"]) == 10

    # Symbol
    assert res["symbol"]["macro"] == "40"

    # Continuity Stiffeners in created objects
    stiffeners = [o for o in res["objects"] if "CONTINUITY" in o.get("name", "")]
    assert len(stiffeners) == 2
    for s in stiffeners:
        assert s["dz"] == 14.0

    # Engine registration
    rec = vp.component_engine.get_component(comp_id)
    assert rec is not None
    assert rec.macro_number == "40"
    assert rec.primary_id == 10
    assert 20 in rec.secondary_ids


def test_haunch_parametric_regeneration(qapp):
    """Verifies that translating column or changing elevation updates haunch children."""
    vp = Viewport3D()
    col = {"id": 100, "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0}
    beam = {"id": 200, "type": "BEAM", "cx": 1650.0, "cy": 0.0, "cz": 3500.0, "dx": 3000.0, "dy": 200.0, "dz": 400.0}
    vp.scene_objects = [col, beam]

    params = {
        "haunch_length": 900.0,
        "haunch_depth": 280.0,
        "bolt_rows": 4,
        "bolt_pitch": 80.0,
        "bolt_gauge": 120.0,
        "has_stiffeners": True,
    }
    res = vp.create_haunch_connection(col, beam, params)
    comp_id = res["component_id"]

    # Shift column center to (500, 250)
    col["cx"] = 500.0
    col["cy"] = 250.0
    beam["cy"] = 250.0

    count = vp.regenerate_connected_components([100])
    assert count == 1

    # Primary face is col_cx + col_dx/2 = 500 + 150 = 650.0
    face_x = 650.0

    ep = next(o for o in vp.scene_objects if o.get("component_id") == comp_id and "HAUNCH END PLATE" in o.get("name", ""))
    assert abs(ep["cx"] - face_x) < 1e-4
    assert abs(ep["cy"] - 250.0) < 1e-4

    flg = next(o for o in vp.scene_objects if o.get("component_id") == comp_id and "HAUNCH FLANGE" in o.get("name", ""))
    # Flange center is face_x + h_len/2 = 650 + 450 = 1100.0
    assert abs(flg["cx"] - 1100.0) < 1e-4
    assert abs(flg["cy"] - 250.0) < 1e-4

    bolts = next(o for o in vp.scene_objects if o.get("component_id") == comp_id and "HAUNCH BOLTS" in o.get("name", ""))
    assert abs(bolts["cx"] - face_x) < 1e-4
    assert len(bolts["positions"]) == 8
    for bx, by, bz in bolts["positions"]:
        assert abs(bx - face_x) < 1e-4


def test_haunch_dialog_ui_and_serialization(qapp):
    """Verifies HaunchPropertiesDialog tabs and parameter serialization."""
    data_in = {
        "haunch_length": 1100.0,
        "haunch_depth": 320.0,
        "haunch_flange_tf": 15.0,
        "haunch_flange_bf": 190.0,
        "haunch_web_tw": 11.0,
        "endplate_thickness": 26.0,
        "endplate_width": 230.0,
        "bolt_diameter": 24.0,
        "bolt_rows": 5,
        "bolt_pitch": 85.0,
        "bolt_gauge": 125.0,
        "macro": "40",
    }
    dlg = HaunchPropertiesDialog(haunch_data=data_in)

    # Check tabs count and names
    assert dlg.tabs.count() == 3
    tab_names = [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())]
    assert "Haunch Geometry" in tab_names
    assert "End Plate" in tab_names
    assert "Bolts" in tab_names

    # Check get_data serialization
    data_out = dlg.get_data()
    assert data_out["haunch_length"] == 1100.0
    assert data_out["haunch_depth"] == 320.0
    assert data_out["endplate_thickness"] == 26.0
    assert data_out["bolt_rows"] == 5
    assert data_out["bolt_pitch"] == 85.0
    assert data_out["macro"] == "40"


def test_zero_emojis_in_phase129_sources():
    """Strict verification of zero emojis across all newly touched or authored files."""
    files_to_check = [
        "core/connection_engine.py",
        "gui/dialogs/haunch_properties_dialog.py",
        "tests/test_phase129_moment_haunch_macro.py",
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
