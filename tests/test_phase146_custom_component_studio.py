"""
test_phase146_custom_component_studio.py

Comprehensive unit test suite for Phase 146:
- Tekla Custom Component Studio Formula Engine (f(x), D1, P1, trig, ceil, floor)
- Variable Table Dependency Solver & Circular Reference Guard
- 3D Sub-Part Plane Bindings (Top Flange, Bottom Flange, Web, Face)
- Parametric Instantiation on Primary and Secondary Framing Members
- Tekla .uel / .nextcomp Interchange Roundtrip
- Headless GUI CustomComponentEditorDialog Verification
- Strict zero-emoji compliance across all tests and assertions.
"""

import os
import sys
import math
import tempfile
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from core.custom_component_engine import (
    ComponentType,
    VariableType,
    ReferencePlane,
    SubPartType,
    ComponentVariable,
    PlaneBinding,
    SubPartDefinition,
    CustomComponentDefinition,
    VariableEngine,
    CustomComponentEngine,
    CustomComponentCatalogManager,
)
from gui.dialogs.custom_component_editor_dialog import CustomComponentEditorDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_variable_formula_evaluator_and_trigonometry():
    """Verifies VariableEngine formula solver with D1/P1 naming and trig functions."""
    vars_dict = {
        "D1": ComponentVariable("D1", VariableType.DISTANCE, 300.0, label="Beam Depth"),
        "D2": ComponentVariable("D2", VariableType.DISTANCE, 0.0, formula="D1 / 2.0 + 50.0", label="Plate Height"),
        "P1": ComponentVariable("P1", VariableType.INTEGER, 0, formula="ceil(D2 / 75.0)", label="Bolt Count"),
        "A1": ComponentVariable("A1", VariableType.NUMBER, 30.0, label="Brace Angle"),
        "D3": ComponentVariable("D3", VariableType.DISTANCE, 0.0, formula="D1 * tan(radians(A1))", label="Gusset Length"),
    }

    resolved = VariableEngine.solve_variables(vars_dict)

    assert resolved["D1"] == 300.0
    assert resolved["D2"] == 200.0  # 300 / 2 + 50
    assert resolved["P1"] == 3       # ceil(200 / 75) = ceil(2.666) = 3
    # D3 = 300 * tan(30 deg) = 300 * 0.57735 = 173.205
    assert abs(resolved["D3"] - 173.205) < 0.01


def test_circular_reference_protection():
    """Verifies that circular formulas do not cause infinite loops and fall back safely."""
    vars_dict = {
        "D1": ComponentVariable("D1", VariableType.DISTANCE, 100.0, formula="D2 + 10.0"),
        "D2": ComponentVariable("D2", VariableType.DISTANCE, 200.0, formula="D1 + 10.0"),
    }

    resolved = VariableEngine.solve_variables(vars_dict)
    assert "D1" in resolved and "D2" in resolved
    # Fallback uses default value
    assert resolved["D1"] in (100.0, 210.0)


def test_plane_bindings_and_subparts_instantiation():
    """Verifies CustomComponentDefinition instantiation and plane binding offsets."""
    comp = CustomComponentDefinition(
        component_id="comp_custom_clip_1",
        name="Parametric Angle Cleat",
        component_type=ComponentType.CONNECTION,
    )

    comp.add_variable(ComponentVariable("D1", VariableType.DISTANCE, 12.0, label="Angle Thickness"))
    comp.add_variable(ComponentVariable("D2", VariableType.DISTANCE, 100.0, label="Angle Leg"))
    comp.add_variable(ComponentVariable("D3", VariableType.DISTANCE, 240.0, label="Angle Length"))
    comp.add_variable(ComponentVariable("P1", VariableType.INTEGER, 3, label="Bolt Rows"))

    # Add angle plate bound to secondary web center
    comp.add_subpart(SubPartDefinition(
        subpart_id="angle_1",
        part_type=SubPartType.PLATE,
        name="Web Angle",
        dimensions={"thickness": "D1", "width": "D2", "length": "D3"},
        bindings=[PlaneBinding("SECONDARY", ReferencePlane.WEB_CENTER, "D1 / 2.0")],
    ))

    # Add bolt group
    comp.add_subpart(SubPartDefinition(
        subpart_id="bolts_1",
        part_type=SubPartType.BOLT_GROUP,
        name="Web Bolts",
        bolt_params={"diameter": 20.0, "rows": 3, "cols": 1, "pitch": 75.0, "gauge": 0.0},
        bindings=[PlaneBinding("SECONDARY", ReferencePlane.WEB_CENTER, "0.0")],
    ))

    col = {
        "id": "COL1",
        "type": "COLUMN",
        "profile": "HEA300",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (0.0, 0.0, 4000.0),
    }
    beam = {
        "id": "BM1",
        "type": "BEAM",
        "profile": "IPE300",
        "start_point": (150.0, 0.0, 3000.0),
        "end_point": (3000.0, 0.0, 3000.0),
    }

    # Instantiate with user override: D3 = 300.0
    created = CustomComponentEngine.instantiate(comp, [col, beam], user_overrides={"D3": 300.0})

    assert len(created) >= 2
    plate = next(o for o in created if o["type"] == "PLATE")
    assert plate["length"] == 300.0
    assert plate["thickness"] == 12.0

    bolts = next(o for o in created if o["type"] == "BOLT_GROUP")
    assert bolts["type"] == "BOLT_GROUP"


def test_tekla_uel_roundtrip_serialization():
    """Verifies exporting component definition to Tekla .uel format and restoring it."""
    comp = CustomComponentDefinition(
        component_id="tpl_moment_bracket",
        name="Moment Flange Bracket",
        component_type=ComponentType.CONNECTION,
        description="Rigid moment connection bracket.",
    )
    comp.add_variable(ComponentVariable("D1", VariableType.DISTANCE, 25.0, label="Flange Thickness"))
    comp.add_variable(ComponentVariable("D2", VariableType.DISTANCE, 450.0, label="Bracket Length"))

    with tempfile.NamedTemporaryFile(suffix=".uel", delete=False) as tf:
        uel_path = tf.name

    try:
        CustomComponentEngine.export_uel(comp, uel_path)
        assert os.path.exists(uel_path)
        assert os.path.getsize(uel_path) > 50

        # Import back
        restored = CustomComponentEngine.import_uel(uel_path)
        assert restored.name == "Moment Flange Bracket"
        assert restored.component_type == ComponentType.CONNECTION
        assert "D1" in restored.variables
        assert restored.variables["D1"].value == 25.0
        assert restored.variables["D2"].value == 450.0
    finally:
        if os.path.exists(uel_path):
            os.remove(uel_path)


def test_custom_component_editor_dialog_headless(qapp):
    """Verifies CustomComponentEditorDialog tab loading and variable population."""
    dlg = CustomComponentEditorDialog()
    assert not dlg.isHidden() or "Custom Component Studio" in dlg.windowTitle()
    assert dlg.tab_widget.count() == 4

    # Check that built-in templates load
    assert len(dlg.catalog_mgr.list_all()) >= 3
    dlg.close()
