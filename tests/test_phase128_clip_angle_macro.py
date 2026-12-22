"""
test_phase128_clip_angle_macro.py

Comprehensive unit test suite for Phase 128:
- Tekla Clip Angle Macro 141 Parity (Two Sided Web Angle)
- Angle cleats, web bolts, and bolted/welded primary support connections
- Automatic geometric regeneration upon primary/secondary member movement
- ClipAngleDialog UI tabs and property serialization
- Strict zero-emoji compliance.
"""

import os
import sys
import pytest

# Ensure OpenBIM root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from gui.viewport_3d import Viewport3D
from gui.dialogs.clip_angle_dialog import ClipAngleDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_clip_angle_141_creation(qapp):
    """Verifies creation of Macro 141 two-sided clip angle connection."""
    vp = Viewport3D()

    col = {
        "id": 100,
        "type": "COLUMN",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2000.0,
        "dx": 300.0,
        "dy": 300.0,
        "dz": 4000.0,
    }
    beam = {
        "id": 200,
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
        "profile": "L100*100*10",
        "bolt_rows": 3,
        "bolt_pitch": 75.0,
        "primary_joint": "Bolted",
        "support_gauge": 110.0,
    }

    res = vp.create_clip_angle_connection(col, beam, params)
    assert res["macro"] == "141"
    comp_id = res["component_id"]

    # Verify two angle cleats
    assert len(res["angles"]) == 2
    for a in res["angles"]:
        assert a["type"] == "PLATE"
        assert a["component_id"] == comp_id

    # Verify bolts (web bolts + support bolts)
    assert len(res["bolts"]) == 2
    web_b = next(b for b in res["bolts"] if "WEB" in b["name"])
    assert len(web_b["positions"]) == 3
    assert web_b["rows"] == 3

    supp_b = next(b for b in res["bolts"] if "SUPPORT" in b["name"])
    assert len(supp_b["positions"]) == 6  # 3 rows x 2 cols
    assert supp_b["gauge"] == 110.0

    # Verify component registered in engine
    rec = vp.component_engine.get_component(comp_id)
    assert rec is not None
    assert rec.macro_number == "141"
    assert rec.primary_id == 100
    assert 200 in rec.secondary_ids


def test_clip_angle_welded_support(qapp):
    """Verifies Macro 141 with shop welded primary joint."""
    vp = Viewport3D()
    col = {"id": 1, "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0}
    beam = {"id": 2, "type": "BEAM", "cx": 1650.0, "cy": 0.0, "cz": 3500.0, "dx": 3000.0, "dy": 200.0, "dz": 400.0}
    vp.scene_objects = [col, beam]

    params = {
        "primary_joint": "Welded",
        "weld_size": 8.0,
    }
    res = vp.create_clip_angle_connection(col, beam, params)
    assert len(res["welds"]) == 1
    w = res["welds"][0]
    assert w["size"] == 8.0
    assert w["weld_type"] == "FILLET"


def test_clip_angle_parametric_regeneration(qapp):
    """Verifies that moving the column moves the angle cleats, web bolts, and support bolts."""
    vp = Viewport3D()
    col = {"id": 10, "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0}
    beam = {"id": 20, "type": "BEAM", "cx": 1650.0, "cy": 0.0, "cz": 3500.0, "dx": 3000.0, "dy": 200.0, "dz": 400.0}
    vp.scene_objects = [col, beam]

    params = {
        "bolt_rows": 3,
        "bolt_pitch": 75.0,
        "primary_joint": "Bolted",
        "support_gauge": 100.0,
    }
    res = vp.create_clip_angle_connection(col, beam, params)
    comp_id = res["component_id"]

    # Shift column to X=400.0, Y=300.0
    col["cx"] = 400.0
    col["cy"] = 300.0
    beam["cy"] = 300.0

    count = vp.regenerate_connected_components([10])
    assert count == 1

    # Support face is at col_cx + col_dx/2 = 400 + 150 = 550.0
    face_x = 550.0
    jx = face_x + 50.0  # 600.0

    web_b = next(b for b in vp.scene_objects if b.get("component_id") == comp_id and "WEB" in b.get("name", ""))
    assert abs(web_b["cx"] - jx) < 1e-4
    assert abs(web_b["cy"] - 300.0) < 1e-4
    for px, py, pz in web_b["positions"]:
        assert abs(px - jx) < 1e-4

    supp_b = next(b for b in vp.scene_objects if b.get("component_id") == comp_id and "SUPPORT" in b.get("name", ""))
    assert abs(supp_b["cx"] - face_x) < 1e-4
    assert abs(supp_b["cy"] - 300.0) < 1e-4
    assert len(supp_b["positions"]) == 6
    for px, py, pz in supp_b["positions"]:
        assert abs(px - face_x) < 1e-4


def test_clip_angle_dialog_tabs_and_data(qapp):
    """Verifies ClipAngleDialog tabs and parameter serialization."""
    data_in = {
        "profile": "L150*100*12",
        "length": 250.0,
        "material": "S355",
        "gap": 12.0,
        "bolt_size": "M24",
        "bolt_standard": "10.9",
        "bolt_rows": 4,
        "bolt_pitch": 80.0,
        "primary_joint": "Bolted",
        "support_gauge": 120.0,
        "weld_size": 8.0,
    }
    dlg = ClipAngleDialog(connection_data=data_in)

    # Check tabs count and names
    assert dlg.tabs.count() == 3
    tab_names = [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())]
    assert "Angle Cleats" in tab_names
    assert "Web Bolts" in tab_names
    assert "Supporting Joint" in tab_names

    # Check get_data serialization
    data_out = dlg.get_data()
    assert data_out["profile"] == "L150*100*12"
    assert data_out["length"] == 250.0
    assert data_out["material"] == "S355"
    assert data_out["bolt_size"] == "M24"
    assert data_out["bolt_rows"] == 4
    assert data_out["support_gauge"] == 120.0
    assert data_out["macro"] == "141"


def test_zero_emojis_in_phase128_sources():
    """Strict verification of zero emojis across all newly touched or authored files."""
    files_to_check = [
        "core/connection_engine.py",
        "gui/dialogs/clip_angle_dialog.py",
        "tests/test_phase128_clip_angle_macro.py",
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
