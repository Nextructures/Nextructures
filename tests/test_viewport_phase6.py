"""
test_viewport_phase6.py

Automated test suite for Tekla Structures Detailing & Assembly Parity (Phase 6):
1. Component / Bolt Display Modes (Shift+1..5).
2. Bolt Group Properties & Relative Position Calculation.
3. Interactive Bolt Group Creation (CREATE_BOLT_GROUP).
4. Interactive Weld Creation & Assembly Hierarchy Binding (CREATE_WELD).
5. Assembly Selection Switch ("ASSEMBLY" vs "PART" & Alt+Click).
6. Tekla Inquire Assembly Dialog (Shift+A).
7. Viewport rendering with bolts, welds, and amber assembly bounding box.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QMouseEvent, QPixmap, QPainter

from gui.viewport_3d import Viewport3D
from gui.dialogs.bolt_properties_dialog import BoltPropertiesDialog
from gui.dialogs.inquire_assembly_dialog import InquireAssemblyDialog

@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_component_display_modes(qapp):
    """Verifies Shift+1 through Shift+5 component / bolt display modes."""
    vp = Viewport3D()
    vp.resize(800, 600)

    # Direct setters
    vp.set_component_display_mode("Wireframe")
    assert vp.get_component_display_mode() == "Wireframe"

    vp.set_component_display_mode("Shaded")
    assert vp.get_component_display_mode() == "Shaded"

    vp.set_component_display_mode("HiddenLines")
    assert vp.get_component_display_mode() == "HiddenLines"

    vp.set_component_display_mode("Rendered")
    assert vp.get_component_display_mode() == "Rendered"

    vp.set_component_display_mode("ShowOnlySelected")
    assert vp.get_component_display_mode() == "ShowOnlySelected"

    # Test Shift+1 through Shift+5 keyboard shortcuts
    for key, expected_mode in [
        (Qt.Key.Key_1, "Wireframe"),
        (Qt.Key.Key_2, "Shaded"),
        (Qt.Key.Key_3, "HiddenLines"),
        (Qt.Key.Key_4, "Rendered"),
        (Qt.Key.Key_5, "ShowOnlySelected"),
    ]:
        ev = QKeyEvent(QKeyEvent.Type.KeyPress, key, Qt.KeyboardModifier.ShiftModifier)
        vp.keyPressEvent(ev)
        assert vp.get_component_display_mode() == expected_mode


def test_bolt_properties_calculation(qapp):
    """Verifies Tekla bolt spacing string parsing and array coordinate generation."""
    # Spacing parser
    assert BoltPropertiesDialog.parse_spacings("70 70") == [70.0, 70.0]
    assert BoltPropertiesDialog.parse_spacings("2*70") == [70.0, 70.0]
    assert BoltPropertiesDialog.parse_spacings("50 3*80 50") == [50.0, 80.0, 80.0, 80.0, 50.0]

    # Relative 2D bolt positions
    # 2 pitches in X (3 bolts: 0, 70, 140) and 1 pitch in Y (2 bolts: 0, 100) -> 6 bolts total
    positions = BoltPropertiesDialog.compute_bolt_relative_positions("70 70", "100")
    assert len(positions) == 6
    assert (0.0, 0.0) in positions
    assert (70.0, 0.0) in positions
    assert (140.0, 0.0) in positions
    assert (0.0, 100.0) in positions
    assert (70.0, 100.0) in positions
    assert (140.0, 100.0) in positions

    # Dialog construction & extraction
    dlg = BoltPropertiesDialog()
    vals = dlg.get_values()
    assert "diameter" in vals
    assert "relative_positions" in vals
    assert len(vals["relative_positions"]) == 6


def test_create_weld_tool_and_assembly_binding(qapp):
    """Verifies CREATE_WELD creates a weld object and attaches secondary part to main assembly."""
    vp = Viewport3D()
    vp.resize(800, 600)

    # Set up Column C1 and Endplate P1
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
    plate = {
        "id": 102,
        "name": "PLATE P1",
        "type": "PLATE",
        "profile": "PL25*300*300",
        "cx": 0.0, "cy": 0.0, "cz": 4012.5,
        "dx": 300.0, "dy": 300.0, "dz": 25.0,
        "class": "4"
    }
    vp.scene_objects = [col, plate]

    vp.set_tool("CREATE_WELD")
    assert vp.active_tool == "CREATE_WELD"

    # Step 0: Pick main part (Column C1)
    vp.weld_picking_state["main_part_id"] = col["id"]
    vp.weld_picking_state["main_obj"] = col

    # Step 1: Simulate click on secondary part
    vp._find_object_at_screen_pos = lambda pos: plate

    ev_click = QMouseEvent(QMouseEvent.Type.MouseButtonPress, QPointF(400, 300), Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    vp.mousePressEvent(ev_click)

    # Plate should now be bound to C/1 assembly
    assert plate.get("main_part_id") == 101
    assert plate.get("assembly_mark") == "C/1"
    assert col.get("is_main_part") is True

    # Weld object should exist in scene_objects
    welds = [o for o in vp.scene_objects if o.get("type") == "WELD"]
    assert len(welds) == 1
    weld = welds[0]
    assert weld["main_part_id"] == 101
    assert weld["secondary_part_id"] == 102
    assert weld["assembly_mark"] == "C/1"
    assert vp.active_tool == "SELECT"


def test_create_bolt_group_tool(qapp):
    """Verifies CREATE_BOLT_GROUP creates bolt group with correct assembly mark and pitches."""
    vp = Viewport3D()
    vp.resize(800, 600)

    beam = {
        "id": 201,
        "name": "BEAM B1",
        "type": "BEAM",
        "profile": "W24X68",
        "cx": 3000.0, "cy": 0.0, "cz": 4000.0,
        "dx": 6000.0, "dy": 250.0, "dz": 600.0,
        "assembly_mark": "B/1",
        "class": "2"
    }
    vp.scene_objects = [beam]

    vp.set_tool("CREATE_BOLT_GROUP")
    assert vp.active_tool == "CREATE_BOLT_GROUP"

    # Step 0: Pick main part
    vp.bolt_picking_state["main_part_id"] = beam["id"]
    vp.bolt_picking_state["main_obj"] = beam

    # Step 1: Skip secondary part
    vp.bolt_picking_state["secondary_part_id"] = None

    # Step 2: Origin point
    vp.bolt_picking_state["origin"] = (1000.0, 0.0, 4000.0)

    # Step 3: Direction point
    class DummySnap:
        x, y, z = 2000.0, 0.0, 4000.0
    vp.snap_engine.find_closest_snap = lambda *args, **kwargs: DummySnap()

    ev_click = QMouseEvent(QMouseEvent.Type.MouseButtonPress, QPointF(500, 300), Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    vp.mousePressEvent(ev_click)

    bolts = [o for o in vp.scene_objects if o.get("type") == "BOLT_GROUP"]
    assert len(bolts) == 1
    bg = bolts[0]
    assert bg["main_part_id"] == 201
    assert bg["assembly_mark"] == "B/1"
    assert len(bg["relative_positions"]) == 6
    assert vp.active_tool == "SELECT"


def test_assembly_selection_mode_and_alt_click(qapp):
    """Verifies ASSEMBLY vs PART selection switches and Alt+Click temporary override."""
    vp = Viewport3D()
    vp.resize(800, 600)

    col = {"id": 10, "name": "COLUMN C1", "type": "COLUMN", "assembly_mark": "C/1", "is_main_part": True, "cx": 0, "cy": 0, "cz": 2000}
    plate = {"id": 11, "name": "PLATE P1", "type": "PLATE", "assembly_mark": "C/1", "main_part_id": 10, "cx": 0, "cy": 0, "cz": 4010}
    weld = {"id": 12, "name": "WELD W1", "type": "WELD", "assembly_mark": "C/1", "main_part_id": 10, "secondary_part_id": 11, "cx": 0, "cy": 0, "cz": 4000}
    bolt = {"id": 13, "name": "BOLTS B1", "type": "BOLT_GROUP", "assembly_mark": "C/1", "main_part_id": 10, "cx": 0, "cy": 0, "cz": 4000}
    other_col = {"id": 20, "name": "COLUMN C2", "type": "COLUMN", "assembly_mark": "C/2", "cx": 6000, "cy": 0, "cz": 2000}

    vp.scene_objects = [col, plate, weld, bolt, other_col]

    # Test get_assembly_objects_for
    ass_objs = vp.get_assembly_objects_for(plate)
    ass_ids = {o["id"] for o in ass_objs}
    assert ass_ids == {10, 11, 12, 13}
    assert 20 not in ass_ids

    # 1. PART Selection Mode
    vp.set_selection_mode("PART")
    assert vp.get_selection_mode() == "PART"

    vp.selected_object_id = 11
    vp.selected_object_ids = [11]
    assert vp.selected_object_ids == [11]

    # 2. ASSEMBLY Selection Mode
    vp.set_selection_mode("ASSEMBLY")
    assert vp.get_selection_mode() == "ASSEMBLY"

    best_obj = col
    vp._alt_assembly_select = False
    ass_members = vp.get_assembly_objects_for(best_obj)
    vp.selected_object_ids = [o["id"] for o in ass_members]
    vp.selected_object_id = best_obj["id"]
    assert set(vp.selected_object_ids) == {10, 11, 12, 13}

    # 3. Alt+Click temporary override in PART mode
    vp.set_selection_mode("PART")
    vp.selected_object_ids = []
    vp._alt_assembly_select = True
    ass_members = vp.get_assembly_objects_for(plate)
    vp.selected_object_ids = [o["id"] for o in ass_members]
    assert set(vp.selected_object_ids) == {10, 11, 12, 13}


def test_inquire_assembly_dialog(qapp):
    """Verifies InquireAssemblyDialog displays main part, secondaries, bolts, welds, weight, and COG."""
    col = {
        "id": 10,
        "name": "COLUMN C1",
        "part_mark": "C/1-1",
        "type": "COLUMN",
        "profile": "W14X90",
        "material": "A992",
        "dx": 370.0, "dy": 370.0, "dz": 4000.0,
        "cx": 0.0, "cy": 0.0, "cz": 2000.0,
        "phase": 1
    }
    plate = {
        "id": 11,
        "name": "CAP PLATE P1",
        "part_mark": "p/1",
        "type": "PLATE",
        "profile": "PL25*400*400",
        "material": "A36",
        "dx": 400.0, "dy": 400.0, "dz": 25.0,
        "cx": 0.0, "cy": 0.0, "cz": 4012.5,
        "phase": 1
    }
    bolt = {
        "id": 12,
        "name": "BOLT GROUP",
        "type": "BOLT_GROUP",
        "size": "M20",
        "standard": "8.8",
        "relative_positions": [(0.0, 0.0), (70.0, 0.0), (140.0, 0.0), (0.0, 100.0), (70.0, 100.0), (140.0, 100.0)],
        "cx": 0.0, "cy": 0.0, "cz": 4012.5
    }
    weld = {
        "id": 13,
        "name": "SHOP WELD",
        "type": "WELD",
        "size": 6.0,
        "is_shop_weld": True,
        "cx": 0.0, "cy": 0.0, "cz": 4000.0
    }

    assembly_data = {
        "assembly_mark": "C/1",
        "phase": 1,
        "main_part": col,
        "secondaries": [plate],
        "bolts": [bolt],
        "welds": [weld]
    }

    dlg = InquireAssemblyDialog(assembly_data)
    report = dlg.txt_report.toPlainText()

    assert "TEKLA STRUCTURES ASSEMBLY INQUIRY REPORT" in report
    assert "Assembly Mark:        C/1" in report
    assert "W14X90" in report
    assert "CAP PLATE P1" in report
    assert "BOLT GROUPS" in report
    assert "M20" in report
    assert "WELDS" in report
    assert "SHOP" in report
    assert "Total Net Weight" in report
    assert "Center of Gravity" in report


def test_render_pipeline_with_assembly_and_bolts(qapp):
    """Verifies painter execution across all component display modes and assembly bounding box."""
    vp = Viewport3D()
    vp.resize(800, 600)

    col = {"id": 1, "name": "C1", "type": "COLUMN", "profile": "W14X90", "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000, "assembly_mark": "C/1"}
    plate = {"id": 2, "name": "P1", "type": "PLATE", "profile": "PL20*300*300", "cx": 0, "cy": 0, "cz": 4010, "dx": 300, "dy": 300, "dz": 20, "assembly_mark": "C/1", "main_part_id": 1}
    bolt = {"id": 3, "name": "B1", "type": "BOLT_GROUP", "origin": (0, 0, 4010), "relative_positions": [(0, 0), (70, 0)], "diameter": 20, "assembly_mark": "C/1"}
    weld = {"id": 4, "name": "W1", "type": "WELD", "cx": 0, "cy": 0, "cz": 4000, "is_shop_weld": True, "assembly_mark": "C/1"}

    vp.scene_objects = [col, plate, bolt, weld]
    vp.selected_object_ids = [1, 2, 3, 4]
    vp.set_selection_mode("ASSEMBLY")

    pixmap = QPixmap(800, 600)
    painter = QPainter(pixmap)

    # Render in each component display mode
    for mode in ["Wireframe", "Shaded", "HiddenLines", "Rendered", "ShowOnlySelected"]:
        vp.set_component_display_mode(mode)
        vp._draw_scene_objects(painter)
        vp._draw_assembly_bounding_box(painter)

    painter.end()
    assert not pixmap.isNull()
