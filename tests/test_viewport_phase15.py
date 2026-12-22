"""
tests/test_viewport_phase15.py

Test Suite for Phase 15 Tekla Structures Parity:
1. Polygon Void Cuts (apply_polygon_cut_to_member, rendering, interactive tool)
2. Part Cut / Copes (apply_part_cut_to_member, rendering, interactive tool)
3. Tekla Component 1003 (Stiffeners) creation, properties dialog, and double-click
4. Tekla Component 141 (Two-Sided Clip Angle) creation, properties dialog, and double-click
5. MainWindow ribbon and menu wiring
"""

import pytest
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QMouseEvent, QKeyEvent

from core.boolean_ops import apply_polygon_cut_to_member, apply_part_cut_to_member
from gui.viewport_3d import Viewport3D
from gui.dialogs.stiffener_properties_dialog import StiffenerPropertiesDialog
from gui.dialogs.clip_angle_properties_dialog import ClipAnglePropertiesDialog
from gui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_apply_polygon_cut_to_member():
    """Verify polygon void cut math and metadata stamping."""
    member = {
        "id": 1,
        "name": "BEAM_B1",
        "type": "BEAM",
        "cx": 1000.0, "cy": 0.0, "cz": 3000.0,
        "dx": 2000.0, "dy": 200.0, "dz": 400.0,
    }
    pts = [
        (500.0, -100.0, 3100.0),
        (800.0, -100.0, 3100.0),
        (800.0, -100.0, 2900.0),
        (500.0, -100.0, 2900.0),
    ]
    res = apply_polygon_cut_to_member(member, pts, cut_depth=200.0)
    assert res is True
    assert "cuts" in member
    cut = member["cuts"][-1]
    assert cut["type"] == "POLYGON_CUT"
    assert len(cut["points"]) == 4
    assert cut["depth"] == 200.0
    assert cut["cut_area"] > 0.0
    assert cut["cut_volume"] > 0.0


def test_apply_part_cut_to_member():
    """Verify part cut (cope) math and metadata stamping."""
    target_beam = {
        "id": 10,
        "name": "SECONDARY_BEAM",
        "type": "BEAM",
        "cx": 1500.0, "cy": 0.0, "cz": 3000.0,
        "dx": 3000.0, "dy": 200.0, "dz": 400.0,
    }
    cutting_column = {
        "id": 20,
        "name": "COLUMN_C1",
        "type": "COLUMN",
        "cx": 0.0, "cy": 0.0, "cz": 1500.0,
        "dx": 350.0, "dy": 350.0, "dz": 3000.0,
    }
    res = apply_part_cut_to_member(target_beam, cutting_column)
    assert res is True
    assert "cuts" in target_beam
    cut = target_beam["cuts"][-1]
    assert cut["type"] == "PART_CUT"
    assert cut["cutting_part_id"] == 20
    assert cut["cutting_part_name"] == "COLUMN_C1"
    assert "cutting_part_bbox" in cut
    min_x, min_y, min_z, max_x, max_y, max_z = cut["cutting_part_bbox"]
    assert max_x > min_x
    assert max_y > min_y
    assert max_z > min_z


def test_create_stiffener_connection_macro_1003(qapp):
    """Verify Tekla Component 1003 (Stiffeners) creation on column/beam."""
    vp = Viewport3D()
    col = {
        "id": 101,
        "name": "COLUMN_C1",
        "type": "COLUMN",
        "cx": 0.0, "cy": 0.0, "cz": 2000.0,
        "dx": 300.0, "dy": 300.0, "dz": 4000.0,
    }
    vp.scene_objects = [col]

    # Both Sides arrangement
    res = vp.create_stiffener_connection(col, {
        "plate_thickness": 16.0,
        "plate_width": 100.0,
        "plate_height": 280.0,
        "chamfer_x": 25.0,
        "chamfer_y": 25.0,
        "arrangement": "Both Sides",
        "weld_size": 8.0,
    })

    assert res["macro"] == "1003"
    assert len(res["plates"]) == 2
    assert len(res["welds"]) == 2
    assert res["symbol"]["macro"] == "1003"
    assert res["symbol"]["type"] == "COMPONENT_SYMBOL"
    assert res["plates"][0]["chamfer_x"] == 25.0
    assert res["plates"][0]["class"] == "5"

    # Single Side arrangement
    res_single = vp.create_stiffener_connection(col, {
        "arrangement": "Single Side",
    })
    assert len(res_single["plates"]) == 1
    assert len(res_single["welds"]) == 1


def test_create_clip_angle_connection_macro_141(qapp):
    """Verify Tekla Component 141 (Two-Sided Clip Angle) creation."""
    vp = Viewport3D()
    primary = {
        "id": 201,
        "name": "GIRDER_G1",
        "type": "BEAM",
        "cx": 0.0, "cy": 0.0, "cz": 3000.0,
        "dx": 6000.0, "dy": 300.0, "dz": 500.0,
    }
    secondary = {
        "id": 202,
        "name": "INFILL_BEAM_B2",
        "type": "BEAM",
        "cx": 2000.0, "cy": 1500.0, "cz": 3000.0,
        "dx": 3000.0, "dy": 180.0, "dz": 350.0,
    }
    vp.scene_objects = [primary, secondary]

    # Bolted primary joint
    res_bolted = vp.create_clip_angle_connection(primary, secondary, {
        "profile": "L100*100*10",
        "primary_joint": "Bolted",
        "bolt_rows": 3,
        "bolt_pitch": 75.0,
        "support_gauge": 100.0,
    })

    assert res_bolted["macro"] == "141"
    assert len(res_bolted["angles"]) == 2
    assert len(res_bolted["bolts"]) == 2  # Web bolts + Support bolts
    assert res_bolted["symbol"]["macro"] == "141"
    assert res_bolted["symbol"]["type"] == "COMPONENT_SYMBOL"
    assert res_bolted["angles"][0]["class"] == "3"

    # Welded primary joint
    res_welded = vp.create_clip_angle_connection(primary, secondary, {
        "profile": "L90*90*8",
        "primary_joint": "Welded",
        "weld_size": 6.0,
    })
    assert len(res_welded["angles"]) == 2
    assert len(res_welded["bolts"]) == 1  # Web bolts only
    assert len(res_welded["welds"]) == 1  # Clip welds


def test_stiffener_properties_dialog_ui(qapp):
    """Test StiffenerPropertiesDialog fields, getters, and setters."""
    data = {
        "plate_thickness": 15.0,
        "plate_width": 110.0,
        "plate_height": 290.0,
        "chamfer_x": 30.0,
        "chamfer_y": 30.0,
        "arrangement": "Both Sides",
        "weld_size": 7.0,
        "material": "S355JR",
        "class": "5",
    }
    dlg = StiffenerPropertiesDialog(current_data=data)
    assert dlg.spin_thickness.value() == 15.0
    assert dlg.spin_width.value() == 110.0
    assert dlg.spin_height.value() == 290.0
    assert dlg.spin_chamfer_x.value() == 30.0
    assert dlg.spin_weld_size.value() == 7.0

    ret = dlg.get_stiffener_data()
    assert ret["plate_thickness"] == 15.0
    assert ret["arrangement"] == "Both Sides"
    assert ret["material"] == "S355JR"


def test_clip_angle_properties_dialog_ui(qapp):
    """Test ClipAnglePropertiesDialog fields, getters, and setters."""
    data = {
        "profile": "L100*100*10",
        "bolt_size": "M20",
        "bolt_rows": 4,
        "bolt_pitch": 70.0,
        "support_gauge": 110.0,
        "primary_joint": "Bolted",
        "material": "A36",
        "class": "3",
    }
    dlg = ClipAnglePropertiesDialog(current_data=data)
    assert dlg.combo_angle.currentText() == "L100*100*10"
    assert dlg.spin_rows.value() == 4
    assert dlg.spin_pitch.value() == 70.0
    assert dlg.spin_gauge.value() == 110.0
    assert "Bolted" in dlg.combo_joint.currentText()

    ret = dlg.get_clip_angle_data()
    assert ret["profile"] == "L100*100*10"
    assert ret["bolt_rows"] == 4
    assert ret["primary_joint"] == "Bolted"


def test_viewport_cut_tools_and_rendering(qapp):
    """Test setting cut tools and rendering polygon/part cuts in Viewport3D."""
    vp = Viewport3D()
    beam = {
        "id": 1,
        "name": "TEST_BEAM",
        "type": "BEAM",
        "cx": 500.0, "cy": 0.0, "cz": 1000.0,
        "dx": 2000.0, "dy": 200.0, "dz": 300.0,
        "cuts": [
            {
                "type": "POLYGON_CUT",
                "points": [(400.0, -100.0, 1100.0), (600.0, -100.0, 1100.0), (500.0, -100.0, 900.0)],
                "depth": 200.0,
            },
            {
                "type": "PART_CUT",
                "cutting_part_id": 2,
                "cutting_part_name": "CUTTER",
                "cutting_part_bbox": (-100.0, -100.0, 800.0, 100.0, 100.0, 1200.0),
            }
        ]
    }
    vp.scene_objects = [beam]

    # Test tools activate
    vp.set_tool("CREATE_POLYGON_CUT")
    assert vp.active_tool == "CREATE_POLYGON_CUT"

    vp.set_tool("CREATE_PART_CUT")
    assert vp.active_tool == "CREATE_PART_CUT"

    # Interactive polygon cut finishing
    vp.set_tool("CREATE_POLYGON_CUT")
    vp._polygon_cut_target_obj = beam
    vp._polygon_cut_points = [
        (100.0, 0.0, 1000.0),
        (200.0, 0.0, 1000.0),
        (200.0, 0.0, 1100.0),
    ]
    vp._finish_polygon_cut()
    assert vp.active_tool == "SELECT"
    assert len(beam["cuts"]) == 3
    assert beam["cuts"][-1]["type"] == "POLYGON_CUT"


def test_symbol_double_click_opens_dialog(qapp):
    """Test double-clicking component symbols 1003 and 141."""
    vp = Viewport3D()
    sym_1003 = {
        "id": 901,
        "name": "Stiffeners (1003)",
        "type": "COMPONENT_SYMBOL",
        "macro": "1003",
        "cx": 0.0, "cy": 0.0, "cz": 0.0,
        "dx": 100.0, "dy": 100.0, "dz": 100.0,
    }
    sym_141 = {
        "id": 902,
        "name": "Two sided clip angle (141)",
        "type": "COMPONENT_SYMBOL",
        "macro": "141",
        "cx": 0.0, "cy": 0.0, "cz": 0.0,
        "dx": 100.0, "dy": 100.0, "dz": 100.0,
    }
    vp.scene_objects = [sym_1003, sym_141]

    # Test open_stiffener_dialog and open_clip_angle_dialog do not throw
    vp.open_stiffener_dialog(sym_1003)
    vp.open_clip_angle_dialog(sym_141)


def test_main_window_wiring_phase15(qapp):
    """Test MainWindow ribbon, menus, and quick launch for Phase 15 tools."""
    from PySide6.QtWidgets import QMenu
    win = MainWindow()

    # Verify Edit menu has cut tools
    menubar = win.menuBar()
    edit_menu = next((m for m in win.findChildren(QMenu) if "Edit" in m.title()), None)
    if not edit_menu:
        edit_menu = next((a.menu() for a in menubar.actions() if "Edit" in a.text()), None)
    assert edit_menu is not None
    actions = [a.text() for a in edit_menu.actions()]
    assert any("Polygon Void Cut" in a for a in actions)
    assert any("Part Cut (Cope)" in a for a in actions)

    # Verify Tools menu has stiffeners and clip angles
    tools_menu = next((m for m in win.findChildren(QMenu) if "Tools" in m.title()), None)
    if not tools_menu:
        tools_menu = next((a.menu() for a in menubar.actions() if "Tools" in a.text()), None)
    assert tools_menu is not None
    tool_actions = [a.text() for a in tools_menu.actions()]
    assert any("Create Stiffeners (1003)" in a for a in tool_actions)
    assert any("Create Clip Angle (141)" in a for a in tool_actions)

    # Test catalog component selection
    win._on_catalog_component_selected({"name": "Stiffeners", "macro": "1003"})
    assert win.viewport.active_tool == "CREATE_STIFFENER"

    win._on_catalog_component_selected({"name": "Two Sided Clip Angle", "macro": "141"})
    assert win.viewport.active_tool == "CREATE_CLIP_ANGLE"
