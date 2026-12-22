"""
test_phase125_component_framework.py

Comprehensive unit test suite for Phase 125:
- Connection Macro Component Framework (ComponentRecord, ComponentEngine)
- Upstream / Downstream parametric dependency tracking
- Automatic geometric regeneration of connection children (base plates, bolts, welds, symbols)
- Applications & Components Catalog Side Panel (ComponentCatalogPanel)
- Viewport3D integration (regenerate_connected_components, activate_macro_by_number)
- Strict zero-emoji compliance.
"""

import os
import sys
import pytest

# Ensure OpenBIM root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from core.connection_engine import ComponentRecord, ComponentEngine
from gui.component_catalog_panel import ComponentCatalogPanel


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_component_record_dataclass():
    """Verifies ComponentRecord fields and defaults."""
    rec = ComponentRecord(
        component_id="COMP_TEST_01",
        macro_number="1042",
        name="Base plate (1042)",
        primary_id=101,
        secondary_ids=[],
        symbol_id=105,
        child_ids=[102, 103, 104],
        parameters={"plate_thickness": 30.0},
        status="VALID"
    )
    assert rec.component_id == "COMP_TEST_01"
    assert rec.macro_number == "1042"
    assert rec.primary_id == 101
    assert rec.secondary_ids == []
    assert rec.child_ids == [102, 103, 104]
    assert rec.parameters["plate_thickness"] == 30.0
    assert rec.status == "VALID"


def test_component_engine_registration_and_lookup():
    """Verifies registration, lookup, and dependency queries in ComponentEngine."""
    engine = ComponentEngine()
    
    rec1 = engine.register_component(
        component_id="BP_01",
        macro_number="1042",
        name="Column Base Plate",
        primary_id=10,
        child_ids=[11, 12]
    )
    assert engine.get_component("BP_01") is rec1

    rec2 = engine.register_component(
        component_id="ST_01",
        macro_number="146",
        name="Shear Tab",
        primary_id=10,
        secondary_ids=[20],
        child_ids=[21, 22]
    )
    assert engine.get_component("ST_01") is rec2

    # Query dependencies for primary part 10
    deps_10 = engine.find_components_for_objects([10])
    assert len(deps_10) == 2
    assert {c.component_id for c in deps_10} == {"BP_01", "ST_01"}

    # Query dependencies for secondary part 20
    deps_20 = engine.find_components_for_objects([20])
    assert len(deps_20) == 1
    assert deps_20[0].component_id == "ST_01"

    # Query dependencies for unrelated part 99
    assert engine.find_components_for_objects([99]) == []

    # Unregister
    removed = engine.unregister_component("BP_01")
    assert removed is rec1
    assert engine.get_component("BP_01") is None
    assert len(engine.find_components_for_objects([10])) == 1


def test_component_engine_scan_scene():
    """Verifies scanning scene objects to auto-discover and index components."""
    engine = ComponentEngine()
    
    scene = [
        {"id": 100, "type": "COLUMN", "name": "C1", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dz": 4000.0},
        {"id": 101, "type": "PLATE", "component_id": "COMP_AUTO_1", "cx": 0.0, "cy": 0.0, "cz": 0.0},
        {"id": 102, "type": "BOLT_GROUP", "component_id": "COMP_AUTO_1", "cx": 0.0, "cy": 0.0, "cz": 0.0},
        {
            "id": 103,
            "type": "COMPONENT_SYMBOL",
            "component_id": "COMP_AUTO_1",
            "macro": "1042",
            "name": "Base plate (1042)",
            "primary_id": 100,
            "status": "VALID",
            "cx": 0.0, "cy": 0.0, "cz": 0.0
        }
    ]

    engine.scan_scene_for_components(scene)
    rec = engine.get_component("COMP_AUTO_1")
    assert rec is not None
    assert rec.macro_number == "1042"
    assert rec.primary_id == 100
    assert 101 in rec.child_ids
    assert 102 in rec.child_ids
    assert rec.symbol_id == 103


def test_component_engine_base_plate_regeneration():
    """Verifies parametric regeneration of base plate child parts when column is relocated."""
    engine = ComponentEngine()

    col = {"id": 1, "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dz": 4000.0, "dx": 300.0, "dy": 300.0}
    plate = {"id": 2, "type": "PLATE", "component_id": "C_BP", "cx": 0.0, "cy": 0.0, "cz": -12.5, "dz": 25.0}
    bolts = {"id": 3, "type": "BOLT_GROUP", "component_id": "C_BP", "cx": 0.0, "cy": 0.0, "cz": -12.5}
    weld = {"id": 4, "type": "WELD", "component_id": "C_BP", "cx": 0.0, "cy": 0.0, "cz": 0.0}
    symbol = {"id": 5, "type": "COMPONENT_SYMBOL", "component_id": "C_BP", "macro": "1042", "primary_id": 1, "cx": 0.0, "cy": 0.0, "cz": 0.0}

    scene = [col, plate, bolts, weld, symbol]
    engine.scan_scene_for_components(scene)

    # Move column in X/Y and change height
    col["cx"] = 1500.0
    col["cy"] = 2500.0
    col["cz"] = 3000.0
    col["dz"] = 6000.0  # base is now at cz - dz/2 = 3000 - 3000 = 0.0

    count = engine.regenerate_all_for_objects([1], scene)
    assert count == 1

    # Check that plate followed the column base
    assert plate["cx"] == 1500.0
    assert plate["cy"] == 2500.0
    assert plate["cz"] == -12.5  # base_z (0.0) - th/2 (12.5)

    # Check bolts followed
    assert bolts["cx"] == 1500.0
    assert bolts["cy"] == 2500.0
    assert len(bolts["positions"]) == 4
    for px, py, pz in bolts["positions"]:
        assert abs(pz - 0.0) < 1e-4

    # Check weld followed
    assert weld["cx"] == 1500.0
    assert weld["cy"] == 2500.0

    # Check symbol followed
    assert symbol["cx"] == 1500.0
    assert symbol["cy"] == 2500.0


def test_component_engine_shear_tab_regeneration():
    """Verifies parametric regeneration of shear tab connection when girder is relocated."""
    engine = ComponentEngine()

    girder = {"id": 10, "type": "BEAM", "cx": 0.0, "cy": 0.0, "cz": 3000.0, "dx": 300.0, "dy": 6000.0, "dz": 400.0}
    secondary = {"id": 20, "type": "BEAM", "cx": 2000.0, "cy": 0.0, "cz": 3000.0, "dx": 3700.0, "dy": 200.0, "dz": 300.0}
    plate = {"id": 21, "type": "PLATE", "component_id": "C_ST", "cx": 150.0, "cy": 0.0, "cz": 3000.0}
    bolts = {"id": 22, "type": "BOLT_GROUP", "component_id": "C_ST", "cx": 210.0, "cy": 0.0, "cz": 3000.0}
    weld = {"id": 23, "type": "WELD", "component_id": "C_ST", "cx": 150.0, "cy": 0.0, "cz": 3000.0}
    symbol = {
        "id": 24, "type": "COMPONENT_SYMBOL", "component_id": "C_ST",
        "macro": "146", "primary_id": 10, "secondary_id": 20,
        "cx": 150.0, "cy": 0.0, "cz": 3000.0
    }

    scene = [girder, secondary, plate, bolts, weld, symbol]
    engine.scan_scene_for_components(scene)

    # Shift girder along Y by +500mm
    girder["cy"] = 500.0
    secondary["cy"] = 500.0

    count = engine.regenerate_all_for_objects([10], scene)
    assert count == 1

    assert plate["cy"] == 500.0
    assert bolts["cy"] == 500.0
    assert weld["cy"] == 500.0
    assert symbol["cy"] == 500.0


def test_component_catalog_panel_ui(qapp):
    """Verifies Applications & Components catalog panel population, filtering, and activation signal."""
    panel = ComponentCatalogPanel()
    assert panel.tree.topLevelItemCount() > 0

    # Test filtering
    panel.search_edit.setText("1042")
    # Found categories should contain the item
    matched = False
    for i in range(panel.tree.topLevelItemCount()):
        cat = panel.tree.topLevelItem(i)
        for j in range(cat.childCount()):
            child = cat.child(j)
            if "1042" in child.text(0):
                matched = True
    assert matched is True

    # Test selection and signal emission
    received_macros = []
    panel.component_activated.connect(received_macros.append)

    # Find the 1042 child item
    for i in range(panel.tree.topLevelItemCount()):
        cat = panel.tree.topLevelItem(i)
        for j in range(cat.childCount()):
            child = cat.child(j)
            if "1042" in child.text(0):
                panel.tree.setCurrentItem(child)
                panel._on_insert_clicked()
                break

    assert len(received_macros) == 1
    assert received_macros[0] == "1042"

    # Test double click
    panel._on_item_double_clicked(child, 0)
    assert len(received_macros) == 2
    assert received_macros[1] == "1042"


def test_viewport_macro_integration(qapp):
    """Verifies Viewport3D integration for regenerating macros and activating macro tools."""
    from gui.viewport_3d import Viewport3D
    vp = Viewport3D()

    # Create dummy column
    col = {
        "id": 50,
        "type": "COLUMN",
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
    vp.selected_object_id = 50

    # Activate macro 1042 on selected column
    vp.activate_macro_by_number("1042")

    # Verify base plate connection was created
    sym = next((o for o in vp.scene_objects if o.get("type") == "COMPONENT_SYMBOL"), None)
    assert sym is not None
    assert sym.get("macro") == "1042"
    assert sym.get("primary_id") == 50

    plate = next((o for o in vp.scene_objects if o.get("type") == "PLATE" and o.get("component_id") == sym["component_id"]), None)
    assert plate is not None
    assert plate["cz"] == -12.5

    # Direct modify column length via _apply_member_length_edit
    vp._apply_member_length_edit(col, 5000.0)

    # Confirm column and base plate updated
    assert col["dz"] == 5000.0
    # Base is at cz - dz/2
    base_z = col["cz"] - col["dz"] / 2.0
    assert plate["cz"] == base_z - 25.0 / 2.0


def test_zero_emojis_in_phase125_sources():
    """Strict verification of zero emojis across all newly touched or authored files."""
    files_to_check = [
        "core/connection_engine.py",
        "gui/component_catalog_panel.py",
        "tests/test_phase125_component_framework.py",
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
