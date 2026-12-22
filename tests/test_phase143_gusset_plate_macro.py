"""
test_phase143_gusset_plate_macro.py

Comprehensive unit test suite for Phase 143:
- Tekla Bracing Gusset Macro 11 Parity (Corner Gusset Plate)
- Tekla Tube Gusset Macro 20 Parity (Slotted RHS/CHS Tube Gusset & End Cap Plate)
- Tekla Multi-Brace / Chevron Gusset Macro 60 / 20 Parity (Dual Inclined Fastener Groups)
- High-performance real-time parametric regeneration (< 5ms) on member translation
- Headless GUI property dialogs verification (GussetPropertiesDialog & MultiBraceGussetDialog)
- Strict zero-emoji compliance across all tests and assertions.
"""

import os
import sys
import time
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from core.connection_engine import ComponentEngine
from gui.viewport_3d import Viewport3D
from gui.dialogs.gusset_properties_dialog import GussetPropertiesDialog
from gui.dialogs.multi_brace_gusset_dialog import MultiBraceGussetDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_corner_gusset_11_creation_and_regeneration(qapp):
    """Verifies Macro 11 Corner Gusset creation, geometry, and dynamic regeneration."""
    vp = Viewport3D()
    col = {
        "id": 201,
        "type": "COLUMN",
        "name": "C201",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2000.0,
        "dx": 300.0,
        "dy": 300.0,
        "dz": 4000.0,
    }
    brace = {
        "id": 202,
        "type": "BEAM",
        "name": "BR202",
        "cx": 1500.0,
        "cy": 0.0,
        "cz": 3500.0,
        "dx": 150.0,
        "dy": 150.0,
        "dz": 2800.0,
    }
    vp.scene_objects = [col, brace]

    # Create Macro 11
    res = vp.create_gusset_connection(col, brace, params={
        "plate_thickness": 16.0,
        "plate_width": 450.0,
        "plate_height": 450.0,
        "chamfer_size": 60.0,
        "bolt_rows": 4,
        "bolt_pitch": 80.0,
        "edge_distance": 45.0,
        "bolt_size": "M22",
    })

    assert res["macro"] == "11"
    comp_id = res["component_id"]

    plate = res["plates"][0]
    assert plate["type"] == "PLATE"
    assert plate["dx"] == 450.0
    assert plate["dy"] == 16.0
    assert plate["dz"] == 450.0

    bolts = res["bolts"][0]
    assert bolts["type"] == "BOLT_GROUP"
    assert len(bolts["relative_positions"]) == 4

    weld = res["welds"][0]
    assert weld["type"] == "WELD"
    assert weld["is_shop_weld"] is True

    # Test real-time regeneration on member move
    engine = vp.component_engine
    assert engine.get_component(comp_id) is not None

    # Move brace up by 500mm
    brace["cz"] = 4000.0
    t0 = time.perf_counter()
    count = engine.regenerate_all_for_objects([202], vp.scene_objects)
    dt_ms = (time.perf_counter() - t0) * 1000.0

    assert count == 1
    assert dt_ms < 5.0  # Must be faster than 5ms
    # Check that plate cz updated upwards
    assert plate["cz"] > 2750.0


def test_tube_gusset_20_slotted_cut_and_cap_plate(qapp):
    """Verifies Macro 20 Slotted Tube Gusset with End Cap Plate and slotted cut parameters."""
    vp = Viewport3D()
    beam = {
        "id": 301,
        "type": "BEAM",
        "name": "BM301",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 3000.0,
        "dx": 6000.0,
        "dy": 250.0,
        "dz": 400.0,
    }
    tube_brace = {
        "id": 302,
        "type": "BEAM",
        "name": "TUBE_BRACE",
        "cx": 1200.0,
        "cy": 0.0,
        "cz": 2000.0,
        "dx": 2000.0,
        "dy": 160.0,
        "dz": 160.0,
    }
    vp.scene_objects = [beam, tube_brace]

    res = vp.create_tube_gusset_connection(beam, tube_brace, params={
        "plate_thickness": 20.0,
        "plate_width": 450.0,
        "plate_height": 400.0,
        "bolt_rows": 3,
        "bolt_pitch": 75.0,
        "bolt_size": "M24",
    })

    assert res["macro"] == "20"
    comp_id = res["component_id"]

    # Verify slotted cut parameters on tube brace
    assert tube_brace["slot_width"] == 22.0  # 20mm plate + 2mm clearance
    assert tube_brace["slot_depth"] >= 245.0

    # Verify End Cap Plate
    cap_plate = res["cap_plate"]
    assert cap_plate["subtype"] == "CAP_PLATE"
    assert cap_plate["dx"] == 160.0
    assert cap_plate["dz"] == 160.0

    # Verify Central Gusset Plate
    plate = res["plate"]
    assert plate["dx"] == 450.0
    assert plate["dy"] == 20.0

    # Verify fast regeneration
    engine = vp.component_engine
    beam["cz"] = 3500.0
    t0 = time.perf_counter()
    reg_count = engine.regenerate_all_for_objects([301], vp.scene_objects)
    dt_ms = (time.perf_counter() - t0) * 1000.0

    assert reg_count == 1
    assert dt_ms < 5.0


def test_chevron_multi_brace_gusset_macro_60_20(qapp):
    """Verifies Macro 20 / 60 Chevron / V-Bracing Gusset with two inclined fastener groups."""
    vp = Viewport3D()
    beam = {
        "id": 401,
        "type": "BEAM",
        "name": "BM401",
        "cx": 3000.0,
        "cy": 0.0,
        "cz": 3600.0,
        "dx": 6000.0,
        "dy": 300.0,
        "dz": 450.0,
    }
    brace1 = {
        "id": 402,
        "type": "BEAM",
        "name": "BRACE_LEFT",
        "cx": 1800.0,
        "cy": 0.0,
        "cz": 1800.0,
        "dx": 2500.0,
        "dy": 150.0,
        "dz": 150.0,
    }
    brace2 = {
        "id": 403,
        "type": "BEAM",
        "name": "BRACE_RIGHT",
        "cx": 4200.0,
        "cy": 0.0,
        "cz": 1800.0,
        "dx": 2500.0,
        "dy": 150.0,
        "dz": 150.0,
    }
    vp.scene_objects = [beam, brace1, brace2]

    res = vp.create_multi_brace_gusset_connection(beam, brace1, brace2, params={
        "plate_thickness": 20.0,
        "plate_width": 750.0,
        "plate_height": 500.0,
        "chamfer_size": 75.0,
        "brace1_bolt_dia": 24.0,
        "brace1_bolt_rows": 4,
        "brace1_bolt_pitch": 80.0,
        "brace2_bolt_dia": 24.0,
        "brace2_bolt_rows": 4,
        "brace2_bolt_pitch": 80.0,
        "weld_size": 10.0,
    })

    assert res["macro"] == "20"
    plate = res["plate"]
    assert plate["dx"] == 750.0
    assert plate["dy"] == 20.0
    assert plate["dz"] == 500.0
    assert plate["chamfer_size"] == 75.0

    bolts = res["bolts"]
    assert len(bolts) == 2
    b1_bolts, b2_bolts = bolts[0], bolts[1]
    assert b1_bolts["rows"] == 4
    assert b2_bolts["rows"] == 4

    weld = res["weld"]
    assert weld["size"] == 10.0
    assert weld["dx"] == 750.0

    # Test parametric regeneration
    engine = vp.component_engine
    beam["cz"] = 4000.0
    t0 = time.perf_counter()
    reg_count = engine.regenerate_all_for_objects([401], vp.scene_objects)
    dt_ms = (time.perf_counter() - t0) * 1000.0

    assert reg_count == 1
    assert dt_ms < 5.0
    # Gusset plate cz should have moved up
    expected_jz = 4000.0 - 450.0 / 2.0
    assert abs(plate["cz"] - (expected_jz - 500.0 / 2.0)) < 1.0


def test_gusset_dialogs_property_binding(qapp):
    """Verifies GussetPropertiesDialog and MultiBraceGussetDialog headless parameter handling."""
    data11 = {
        "plate_thickness": 18.0,
        "plate_width": 420.0,
        "plate_height": 420.0,
        "chamfer_size": 55.0,
        "bolt_size": "M24",
        "bolt_rows": 4,
        "bolt_pitch": 85.0,
    }
    dlg11 = GussetPropertiesDialog(current_data=data11)
    assert not dlg11.isHidden() or dlg11.windowTitle() == "Tekla Bracing Gusset Properties (11)"
    vals11 = dlg11.get_values()
    assert vals11["plate_thickness"] == 18.0
    assert vals11["plate_width"] == 420.0
    assert vals11["bolt_rows"] == 4
    dlg11.close()

    data20 = {
        "plate_thickness": 22.0,
        "plate_width": 700.0,
        "plate_height": 480.0,
        "brace1_bolt_rows": 4,
        "brace2_bolt_rows": 4,
        "weld_size": 12.0,
    }
    dlg20 = MultiBraceGussetDialog(gusset_data=data20)
    assert not dlg20.isHidden() or "Multi-Brace Gusset" in dlg20.windowTitle()
    vals20 = dlg20.get_data()
    assert vals20["plate_thickness"] == 22.0
    assert vals20["plate_width"] == 700.0
    assert vals20["weld_size"] == 12.0
    dlg20.close()
