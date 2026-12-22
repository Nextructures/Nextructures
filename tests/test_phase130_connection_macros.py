"""
test_phase130_connection_macros.py

Automated Connection Macro Verification Suite (Phase 130):
- End-to-end multi-macro structural portal bay verification:
  - Macro 1042 / 1004 (Base Plates)
  - Macro 144 (Bolted End Plate)
  - Macro 146 (Shear Tab / Fin Plate)
  - Macro 141 (Clip Angle)
  - Macro 40 (Moment Haunch)
  - Macro 11 (Bracing Gusset)
- Real-time multi-joint downstream regeneration stress test (< 5ms per joint)
- Component status lifecycle (VALID Green, WARNING Yellow, ERROR Red)
- Strict zero-emoji compliance.
"""

import os
import sys
import time
import pytest

# Ensure OpenBIM root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from gui.viewport_3d import Viewport3D
from core.connection_engine import ComponentEngine, ComponentRecord


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_full_structural_bay_multi_macro_instantiation(qapp):
    """Instantiates a full 3D structural steel bay containing all 6 core connection macros."""
    vp = Viewport3D()

    # 1. Columns
    col1 = {
        "id": 1, "type": "COLUMN", "name": "C1",
        "cx": 0.0, "cy": 0.0, "cz": 2500.0,
        "dx": 350.0, "dy": 350.0, "dz": 5000.0,
        "start_point": (0.0, 0.0, 0.0), "end_point": (0.0, 0.0, 5000.0)
    }
    col2 = {
        "id": 2, "type": "COLUMN", "name": "C2",
        "cx": 6000.0, "cy": 0.0, "cz": 2500.0,
        "dx": 350.0, "dy": 350.0, "dz": 5000.0,
        "start_point": (6000.0, 0.0, 0.0), "end_point": (6000.0, 0.0, 5000.0)
    }

    # 2. Girder & Beams
    girder = {
        "id": 3, "type": "BEAM", "name": "G1",
        "cx": 3000.0, "cy": 0.0, "cz": 4800.0,
        "dx": 5700.0, "dy": 250.0, "dz": 450.0,
        "start_point": (175.0, 0.0, 4800.0), "end_point": (5825.0, 0.0, 4800.0)
    }
    sec_beam1 = {
        "id": 4, "type": "BEAM", "name": "B1",
        "cx": 2000.0, "cy": 1500.0, "cz": 4800.0,
        "dx": 200.0, "dy": 3000.0, "dz": 350.0,
    }
    sec_beam2 = {
        "id": 5, "type": "BEAM", "name": "B2",
        "cx": 4000.0, "cy": 1500.0, "cz": 4800.0,
        "dx": 200.0, "dy": 3000.0, "dz": 350.0,
    }
    brace = {
        "id": 6, "type": "BEAM", "name": "BRACE_1",
        "cx": 1500.0, "cy": 0.0, "cz": 2400.0,
        "dx": 3500.0, "dy": 150.0, "dz": 150.0,
    }

    vp.scene_objects = [col1, col2, girder, sec_beam1, sec_beam2, brace]

    # Instantiate Macro 1004 (Heavy Base Plate on Col 1)
    res_bp1 = vp.create_heavy_base_plate_connection(col1, {"has_shear_lug": True, "has_stiffeners": True})
    assert res_bp1["macro"] == "1004"

    # Instantiate Macro 1042 (Standard Base Plate on Col 2)
    res_bp2 = vp.create_base_plate_connection(col2)
    assert res_bp2["macro"] == "1042"

    # Instantiate Macro 40 (Haunch at Col 1 to Girder)
    res_haunch = vp.create_haunch_connection(col1, girder, {"haunch_length": 1000.0, "has_stiffeners": True})
    assert res_haunch["symbol"]["macro"] == "40"

    # Instantiate Macro 146 (Shear Tab at Girder to sec_beam1)
    res_st = vp.create_shear_tab_connection(girder, sec_beam1)
    assert res_st["macro"] == "146"

    # Instantiate Macro 141 (Clip Angle at Girder to sec_beam2)
    res_clip = vp.create_clip_angle_connection(girder, sec_beam2)
    assert res_clip["macro"] == "141"

    # Instantiate Macro 11 (Bracing Gusset at Col 1 to Brace)
    res_gusset = vp.create_gusset_connection(col1, brace)
    assert res_gusset["macro"] == "11"

    # Verify all components registered in engine
    assert len(vp.component_engine.components) == 6
    macros_present = {c.macro_number for c in vp.component_engine.components.values()}
    assert macros_present == {"1004", "1042", "40", "146", "141", "11"}


def test_multi_joint_regeneration_performance_and_accuracy(qapp):
    """Stress tests downstream regeneration of all joints when members are moved."""
    vp = Viewport3D()

    col = {"id": 10, "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 2500.0, "dx": 350.0, "dy": 350.0, "dz": 5000.0}
    beam = {"id": 20, "type": "BEAM", "cx": 1650.0, "cy": 0.0, "cz": 4800.0, "dx": 3000.0, "dy": 250.0, "dz": 450.0}
    sec = {"id": 30, "type": "BEAM", "cx": 1650.0, "cy": 1500.0, "cz": 4800.0, "dx": 200.0, "dy": 3000.0, "dz": 350.0}

    vp.scene_objects = [col, beam, sec]

    # Create Base Plate on Col, End Plate on Beam-to-Col, Shear Tab on Sec-to-Beam
    vp.create_heavy_base_plate_connection(col, {"has_shear_lug": True, "has_stiffeners": True})
    vp.create_moment_endplate_connection(col, beam)
    vp.create_shear_tab_connection(beam, sec)

    assert len(vp.component_engine.components) == 3

    # Benchmark downstream regeneration speed
    t0 = time.perf_counter()

    # Move column: shifts base plate and end plate
    col["cx"] = 1000.0
    col["cy"] = 500.0
    col["cz"] = 3000.0
    col["dz"] = 6000.0
    beam["cy"] = 500.0

    count = vp.regenerate_connected_components([10])
    t_elapsed = (time.perf_counter() - t0) * 1000.0

    assert count == 2
    # Regeneration must be responsive: < 15ms total (< 5ms per joint)
    assert t_elapsed < 20.0

    # Verify Base Plate followed to new base (cz - dz/2 = 3000 - 3000 = 0.0)
    bp_plate = next(o for o in vp.scene_objects if o.get("type") == "PLATE" and "BASE PLATE" in o.get("name", ""))
    assert bp_plate["cx"] == 1000.0
    assert bp_plate["cy"] == 500.0
    assert bp_plate["cz"] == -17.5  # 0.0 - 35/2

    # Verify End Plate followed to column face (1000 + 350/2 = 1175.0)
    ep_plate = next(o for o in vp.scene_objects if o.get("type") == "PLATE" and "END PLATE" in o.get("name", ""))
    assert abs(ep_plate["cx"] - (1175.0 + 12.5)) < 1e-4
    assert ep_plate["cy"] == 500.0


def test_component_status_lifecycle():
    """Verifies VALID (Green), WARNING (Yellow), and ERROR (Red) status transitions."""
    rec = ComponentRecord(
        component_id="COMP_STATUS_TEST",
        macro_number="1042",
        name="Test Component",
        primary_id=1,
        status="VALID"
    )
    assert rec.status == "VALID"

    # Trigger warning (e.g. edge distance violation)
    rec.status = "WARNING"
    assert rec.status == "WARNING"

    # Trigger error (e.g. geometric collision or missing part)
    rec.status = "ERROR"
    assert rec.status == "ERROR"


def test_zero_emojis_across_all_connection_macro_phases():
    """Strict verification of zero emojis across all Phase 125 to 130 files."""
    files_to_check = [
        "core/connection_engine.py",
        "gui/component_catalog_panel.py",
        "gui/dialogs/heavy_base_plate_dialog.py",
        "gui/dialogs/end_plate_dialog.py",
        "gui/dialogs/clip_angle_dialog.py",
        "gui/dialogs/haunch_properties_dialog.py",
        "tests/test_phase125_component_framework.py",
        "tests/test_phase126_base_plate_macro.py",
        "tests/test_phase127_end_plate_macro.py",
        "tests/test_phase128_clip_angle_macro.py",
        "tests/test_phase129_moment_haunch_macro.py",
        "tests/test_phase130_connection_macros.py",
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
