"""
test_viewport_phase7.py

Automated test suite for Tekla Structures Detailing & Viewport Parity (Phase 7):
1. Component Selection Switch (COMPONENTS vs PARTS vs ASSEMBLY).
2. Base Plate Connection Macro 1042 Placement & Child Fastener Generation.
3. Moment End Plate Macro 144 Placement & Child Generation.
4. Shear Tab Macro 146 Placement & Child Generation.
5. Member Splice Macro 77 Placement & Child Generation.
6. 3D Tekla Component Cone Symbols (Green #22c55e, Yellow #eab308, Red #ef4444) Rendering.
7. Component Cascading Deletion (Deleting symbol/component removes plates, bolts, welds).
8. Interactive 2-Step Viewport Picking Workflows.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QMouseEvent, QPixmap, QPainter

from gui.viewport_3d import Viewport3D
from gui.selection_snap_toolbar import TeklaBottomBar


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_component_selection_mode_switch(qapp):
    """Verifies COMPONENTS, PARTS, and ASSEMBLY selection switches and mutual exclusivity."""
    vp = Viewport3D()
    vp.resize(800, 600)

    # 1. Direct viewport selection modes
    vp.set_selection_mode("COMPONENTS")
    assert vp.get_selection_mode() == "COMPONENTS"

    vp.set_selection_mode("ASSEMBLY")
    assert vp.get_selection_mode() == "ASSEMBLY"

    vp.set_selection_mode("PARTS")
    assert vp.get_selection_mode() == "PARTS"

    # 2. Bottom bar UI synchronization and mutual exclusivity
    bar = TeklaBottomBar()
    
    # Switch to COMPONENTS
    bar.set_selection_mode_ui("COMPONENTS")
    assert bar.sel_components.isChecked() is True
    assert bar.sel_assemblies.isChecked() is False
    assert bar.sel_parts.isChecked() is False

    # Switch to ASSEMBLY
    bar.set_selection_mode_ui("ASSEMBLY")
    assert bar.sel_assemblies.isChecked() is True
    assert bar.sel_components.isChecked() is False
    assert bar.sel_parts.isChecked() is False

    # Switch to PART
    bar.set_selection_mode_ui("PART")
    assert bar.sel_parts.isChecked() is True
    assert bar.sel_components.isChecked() is False
    assert bar.sel_assemblies.isChecked() is False


def test_create_base_plate_connection(qapp):
    """Verifies creation of Tekla Macro 1042 Base Plate connection, fasteners, welds, and cone symbol."""
    vp = Viewport3D()
    vp.resize(800, 600)

    col = {
        "id": 101,
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X90",
        "cx": 0.0, "cy": 0.0, "cz": 2000.0,
        "dx": 370.0, "dy": 370.0, "dz": 4000.0,
        "assembly_mark": "C/1",
        "class": "1"
    }
    vp.scene_objects = [col]

    res = vp.create_base_plate_connection(col)
    assert res["macro"] == "1042"
    comp_id = res["component_id"]

    # Check child objects in scene
    comp_objs = vp.get_component_objects_for(res["symbol"])
    assert len(comp_objs) == 4  # plate, anchor bolts, weld, symbol
    for o in comp_objs:
        assert o["component_id"] == comp_id

    # Verify plate geometry
    plate = res["plate"]
    assert plate["type"] == "PLATE"
    assert plate["dz"] == 25.0
    assert plate["main_part_id"] == 101
    assert plate["class"] == "4"

    # Verify anchor bolts
    bolts = res["bolts"]
    assert bolts["type"] == "BOLT_GROUP"
    assert bolts["diameter"] == 24.0
    assert len(bolts["relative_positions"]) == 4

    # Verify symbol
    sym = res["symbol"]
    assert sym["type"] == "COMPONENT_SYMBOL"
    assert sym["macro"] == "1042"
    assert sym["status"] == "VALID"


def test_create_moment_endplate_connection(qapp):
    """Verifies creation of Tekla Macro 144 Moment End Plate knee/apex connection."""
    vp = Viewport3D()
    vp.resize(800, 600)

    col = {
        "id": 10,
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X90",
        "cx": 0.0, "cy": 0.0, "cz": 4000.0,
        "dx": 370.0, "dy": 370.0, "dz": 4000.0,
        "assembly_mark": "C/1"
    }
    beam = {
        "id": 20,
        "name": "RAFTER R1",
        "type": "BEAM",
        "profile": "W24X68",
        "cx": 3000.0, "cy": 0.0, "cz": 4000.0,
        "dx": 6000.0, "dy": 250.0, "dz": 600.0,
        "assembly_mark": "R/1"
    }
    vp.scene_objects = [col, beam]

    res = vp.create_moment_endplate_connection(col, beam)
    assert res["macro"] == "144"
    assert res["plate"]["type"] == "PLATE"
    assert res["bolts"]["type"] == "BOLT_GROUP"
    assert len(res["bolts"]["relative_positions"]) == 8  # 4x2 moment bolt array
    assert res["symbol"]["status"] == "VALID"


def test_create_shear_tab_connection(qapp):
    """Verifies creation of Tekla Macro 146 Shear Tab / Clip connection."""
    vp = Viewport3D()
    vp.resize(800, 600)

    primary = {
        "id": 30,
        "name": "GIRDER G1",
        "type": "BEAM",
        "profile": "W24X84",
        "cx": 0.0, "cy": 3000.0, "cz": 4000.0,
        "dx": 300.0, "dy": 6000.0, "dz": 600.0,
        "assembly_mark": "G/1"
    }
    secondary = {
        "id": 40,
        "name": "BEAM B1",
        "type": "BEAM",
        "profile": "W16X40",
        "cx": 3000.0, "cy": 3000.0, "cz": 4000.0,
        "dx": 6000.0, "dy": 200.0, "dz": 400.0,
        "assembly_mark": "B/1"
    }
    vp.scene_objects = [primary, secondary]

    res = vp.create_shear_tab_connection(primary, secondary)
    assert res["macro"] == "146"
    assert res["plate"]["type"] == "PLATE"
    assert res["bolts"]["type"] == "BOLT_GROUP"
    assert len(res["bolts"]["relative_positions"]) == 3  # 3x1 shear bolt array
    assert res["weld"]["type"] == "WELD"
    assert res["symbol"]["macro"] == "146"


def test_create_splice_connection(qapp):
    """Verifies creation of Tekla Macro 77 Member Splice connection."""
    vp = Viewport3D()
    vp.resize(800, 600)

    part1 = {
        "id": 50,
        "name": "COL LOWER",
        "type": "COLUMN",
        "profile": "W14X120",
        "cx": 0.0, "cy": 0.0, "cz": 2000.0,
        "dx": 370.0, "dy": 370.0, "dz": 4000.0,
        "assembly_mark": "C/1"
    }
    part2 = {
        "id": 51,
        "name": "COL UPPER",
        "type": "COLUMN",
        "profile": "W14X90",
        "cx": 0.0, "cy": 0.0, "cz": 6000.0,
        "dx": 370.0, "dy": 370.0, "dz": 4000.0,
        "assembly_mark": "C/2"
    }
    vp.scene_objects = [part1, part2]

    res = vp.create_splice_connection(part1, part2)
    assert res["macro"] == "77"
    assert res["flange_plate"]["type"] == "PLATE"
    assert res["web_plate"]["type"] == "PLATE"
    assert res["bolts"]["type"] == "BOLT_GROUP"
    assert res["symbol"]["type"] == "COMPONENT_SYMBOL"


def test_component_cone_rendering_and_display_modes(qapp):
    """Verifies 3D tetrahedral cone rendering for VALID, WARNING, ERROR states and display modes."""
    vp = Viewport3D()
    vp.resize(800, 600)

    sym_valid = {
        "id": 1,
        "name": "Base plate (1042)",
        "type": "COMPONENT_SYMBOL",
        "macro": "1042",
        "status": "VALID",
        "cx": 0.0, "cy": 0.0, "cz": 0.0,
        "dx": 120.0, "dy": 120.0, "dz": 160.0
    }
    sym_warn = {
        "id": 2,
        "name": "End plate (144)",
        "type": "COMPONENT_SYMBOL",
        "macro": "144",
        "status": "WARNING",
        "cx": 2000.0, "cy": 0.0, "cz": 0.0,
        "dx": 120.0, "dy": 120.0, "dz": 160.0
    }
    sym_err = {
        "id": 3,
        "name": "Shear tab (146)",
        "type": "COMPONENT_SYMBOL",
        "macro": "146",
        "status": "ERROR",
        "cx": 4000.0, "cy": 0.0, "cz": 0.0,
        "dx": 120.0, "dy": 120.0, "dz": 160.0
    }
    vp.scene_objects = [sym_valid, sym_warn, sym_err]

    pixmap = QPixmap(800, 600)
    painter = QPainter(pixmap)

    for mode in ["Wireframe", "Shaded", "HiddenLines", "Rendered", "ShowOnlySelected"]:
        vp.set_component_display_mode(mode)
        vp._draw_scene_objects(painter)

    painter.end()
    assert not pixmap.isNull()


def test_component_cascading_deletion(qapp):
    """Verifies that deleting a component removes the symbol and all child plates, bolts, and welds."""
    vp = Viewport3D()
    vp.resize(800, 600)

    col = {
        "id": 100,
        "name": "COLUMN C1",
        "type": "COLUMN",
        "cx": 0.0, "cy": 0.0, "cz": 2000.0,
        "dx": 370.0, "dy": 370.0, "dz": 4000.0
    }
    vp.scene_objects = [col]

    res = vp.create_base_plate_connection(col)
    comp_id = res["component_id"]
    sym = res["symbol"]

    # Verify 5 objects exist: column + 4 component objects
    assert len(vp.scene_objects) == 5

    # 1. Select the component symbol and delete
    vp.selected_object_id = sym["id"]
    vp.selected_object_ids = [sym["id"]]
    vp.delete_selected_object()

    # After deletion, only the original column remains
    assert len(vp.scene_objects) == 1
    assert vp.scene_objects[0]["id"] == 100
    assert not any(o.get("component_id") == comp_id for o in vp.scene_objects)


def test_interactive_connection_picking(qapp):
    """Verifies interactive viewport clicking for connection placement tools."""
    vp = Viewport3D()
    vp.resize(800, 600)

    col = {
        "id": 10,
        "name": "COLUMN C1",
        "type": "COLUMN",
        "cx": 0.0, "cy": 0.0, "cz": 2000.0,
        "dx": 370.0, "dy": 370.0, "dz": 4000.0
    }
    beam = {
        "id": 20,
        "name": "BEAM B1",
        "type": "BEAM",
        "cx": 2000.0, "cy": 0.0, "cz": 4000.0,
        "dx": 4000.0, "dy": 250.0, "dz": 500.0
    }
    vp.scene_objects = [col, beam]

    # Test 1-step CREATE_BASE_PLATE
    vp.set_tool("CREATE_BASE_PLATE")
    vp._find_object_at_screen_pos = lambda pos: col
    ev1 = QMouseEvent(QMouseEvent.Type.MouseButtonPress, QPointF(400, 300), Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    vp.mousePressEvent(ev1)

    assert vp.active_tool == "SELECT"
    assert any(o.get("macro") == "1042" for o in vp.scene_objects)

    # Test 2-step CREATE_MOMENT_ENDPLATE
    vp.set_tool("CREATE_MOMENT_ENDPLATE")
    # Click 1: pick main part (column)
    vp._find_object_at_screen_pos = lambda pos: col
    vp.mousePressEvent(ev1)
    assert vp.component_picking_state.get("primary_id") == 10
    assert vp.active_tool == "CREATE_MOMENT_ENDPLATE"

    # Click 2: pick secondary beam
    vp._find_object_at_screen_pos = lambda pos: beam
    vp.mousePressEvent(ev1)
    assert vp.active_tool == "SELECT"
    assert any(o.get("macro") == "144" for o in vp.scene_objects)
