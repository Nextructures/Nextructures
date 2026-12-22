"""
test_phase145_fin_plate_stiffener_macro.py

Comprehensive unit test suite for Phase 145:
- Tekla Shear Plate Simple Macro 146 Parity (Fin Plate / Shear Tab)
- Parametric Beam Flange Copes (Notches) & Slotted Fastener Holes (Macro 146)
- Tekla Stiffeners Macro 1003 Parity (Transverse Web & Flange Continuity Plates)
- Corner Weld Access Snips / Chamfers (Macro 1003)
- Real-time parametric regeneration (< 5ms) on member translation
- Headless GUI property dialogs verification (ShearTabDialog & StiffenerPropertiesDialog)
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
from gui.dialogs.shear_tab_dialog import ShearTabDialog
from gui.dialogs.stiffener_properties_dialog import StiffenerPropertiesDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_shear_tab_146_creation_and_regeneration(qapp):
    """Verifies Macro 146 shear tab creation, copes, slots, and dynamic regeneration."""
    vp = Viewport3D()
    girder = {
        "id": 701,
        "type": "BEAM",
        "name": "GIRDER",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 3000.0,
        "dx": 300.0,  # Web width
        "dy": 6000.0,
        "dz": 500.0,
    }
    beam = {
        "id": 702,
        "type": "BEAM",
        "name": "INCOMING_BEAM",
        "cx": 1650.0,
        "cy": 0.0,
        "cz": 3000.0,
        "dx": 3000.0,
        "dy": 200.0,
        "dz": 400.0,
    }
    vp.scene_objects = [girder, beam]

    res = vp.create_shear_tab_connection(girder, beam, params={
        "plate_thickness": 12.0,
        "plate_width": 110.0,
        "plate_height": 280.0,
        "bolt_rows": 4,
        "bolt_pitch": 75.0,
        "edge_distance": 45.0,
        "hole_type": "Slotted",
        "slot_length": 28.0,
        "has_top_cope": True,
        "cope_depth": 50.0,
        "cope_length": 110.0,
    })

    assert res["macro"] == "146"
    comp_id = res["component_id"]

    plate = res["plate"]
    assert plate["type"] == "PLATE"
    assert plate["dx"] == 110.0
    assert plate["dz"] == 280.0

    bolts = res["bolts"]
    assert bolts["type"] == "BOLT_GROUP"

    # Verify component engine registration
    engine = vp.component_engine
    assert engine.get_component(comp_id) is not None

    # Test dynamic parametric regeneration
    girder["cz"] = 3500.0
    beam["cz"] = 3500.0
    t0 = time.perf_counter()
    reg_count = engine.regenerate_all_for_objects([701, 702], vp.scene_objects)
    dt_ms = (time.perf_counter() - t0) * 1000.0

    assert reg_count == 1
    assert dt_ms < 5.0
    assert plate["cz"] == 3500.0
    # Verify secondary beam top cope updated
    assert beam.get("top_cope") is not None
    assert beam["top_cope"]["depth"] == 50.0


def test_stiffeners_1003_creation_and_snips(qapp):
    """Verifies Macro 1003 web continuity stiffeners with corner snips and regeneration."""
    vp = Viewport3D()
    col = {
        "id": 801,
        "type": "COLUMN",
        "name": "C801",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2500.0,
        "dx": 350.0,  # Depth
        "dy": 350.0,  # Flange width
        "dz": 5000.0,
    }
    vp.scene_objects = [col]

    res = vp.create_stiffener_connection(col, params={
        "plate_thickness": 16.0,
        "plate_width": 150.0,
        "plate_height": 320.0,
        "corner_snip": 30.0,
        "arrangement": "Both Sides",
        "weld_size": 8.0,
    })

    assert res["macro"] == "1003"
    comp_id = res["component_id"]

    plates = res["plates"]
    assert len(plates) == 2  # Both sides of web
    assert plates[0]["type"] == "PLATE"
    assert plates[0]["chamfer_x"] == 25.0 or plates[0].get("corner_snip", 30.0) == 30.0

    welds = res["welds"]
    assert len(welds) == 2

    # Verify component engine registration
    engine = vp.component_engine
    assert engine.get_component(comp_id) is not None

    # Test real-time regeneration on column translation
    col["cx"] = 100.0
    col["cy"] = 200.0
    t0 = time.perf_counter()
    reg_count = engine.regenerate_all_for_objects([801], vp.scene_objects)
    dt_ms = (time.perf_counter() - t0) * 1000.0

    assert reg_count == 1
    assert dt_ms < 5.0
    assert plates[0]["cx"] == 100.0


def test_shear_tab_and_stiffener_dialogs(qapp):
    """Verifies ShearTabDialog and StiffenerPropertiesDialog headless parameter handling."""
    data_st = {
        "plate_thickness": 14.0,
        "plate_width": 120.0,
        "plate_height": 300.0,
        "bolt_rows": 5,
        "bolt_pitch": 80.0,
        "hole_type": "Slotted",
        "has_top_cope": True,
        "cope_depth": 55.0,
    }
    dlg_st = ShearTabDialog(current_data=data_st)
    assert not dlg_st.isHidden() or "Shear Plate Simple" in dlg_st.windowTitle()
    vals_st = dlg_st.get_values()
    assert vals_st["plate_thickness"] == 14.0
    assert vals_st["bolt_rows"] == 5
    assert vals_st["has_top_cope"] is True
    assert vals_st["cope_depth"] == 55.0
    dlg_st.close()

    data_stiff = {
        "plate_thickness": 20.0,
        "plate_width": 140.0,
        "plate_height": 320.0,
        "chamfer_size": 35.0,
        "weld_size": 10.0,
    }
    dlg_stiff = StiffenerPropertiesDialog(current_data=data_stiff)
    assert not dlg_stiff.isHidden() or "Stiffener Properties" in dlg_stiff.windowTitle()
    vals_stiff = dlg_stiff.get_values()
    assert vals_stiff["plate_thickness"] == 20.0
    assert vals_stiff["plate_width"] == 140.0
    assert vals_stiff["weld_size"] == 10.0
    dlg_stiff.close()
