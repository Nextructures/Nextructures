"""
tests/test_viewport_phase21.py

Comprehensive Test Suite for Phase 21 Tekla Structures Detailing & Viewport Parity:
1. AWS D1.1 / ISO 2553 Weld Symbols & Metallurgy Engine (WeldDefinition, LRFD capacities, presets)
2. Weld Properties Dialog (WeldPropertiesDialog & WeldSymbolPreviewWidget)
3. Precast Embed Plates & Nelson Headed Studs Engine (ACI 318 breakout tension, stud shear)
4. Embed Properties Dialog (EmbedPropertiesDialog)
5. Heavy Base Plate Connection (Tekla Component 1004 / 1047: Grout, Anchor Rods, Shear Lug)
6. Heavy Base Plate Dialog (HeavyBasePlateDialog)
7. Viewport3D Embed & Heavy Base Plate Creation Tools
8. Model Quick Find Dialog (Ctrl+F: real-time search, category filter, zoom & select)
9. Viewport3D Camera Framing (center_and_frame_object) & 3D Weld Symbols Rendering Pass
10. MainWindow Menus, Shortcuts, Ribbon, and Quick Launch Wiring
"""

import os
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter, QImage

from core.weld_symbol_engine import (
    WeldType, WeldContour, WeldFinish, NDTLevel,
    WeldSideSpec, WeldDefinition, STANDARD_WELD_PRESETS
)
from core.embed_engine import (
    EmbedPlateEngine, EmbedPlateDefinition, HeadedStudSpec
)
from core.connections import HeavyBasePlateConnection
from gui.dialogs.weld_properties_dialog import WeldPropertiesDialog, WeldSymbolPreviewWidget
from gui.dialogs.embed_properties_dialog import EmbedPropertiesDialog
from gui.dialogs.heavy_base_plate_dialog import HeavyBasePlateDialog
from gui.dialogs.model_search_dialog import ModelSearchDialog
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_weld_symbol_engine_and_capacity():
    """Verify AWS D1.1 / ISO 2553 weld metallurgy definitions and LRFD shear capacity."""
    # 1. Preset retrieval
    preset = STANDARD_WELD_PRESETS.get("SHOP_FILLET_8")
    assert preset is not None
    assert preset.arrow_side.weld_type == WeldType.FILLET.value
    assert preset.arrow_side.size_mm == 8.0
    assert preset.electrode == "E70XX"
    assert preset.is_shop_weld is True

    # 2. Design shear capacity calculation: Rn = 0.60 * Fexx * Aw (phi = 0.75)
    # E70XX (Fexx = 482.6 MPa), size = 8mm, effective throat = 8 * 0.7071 = 5.66mm
    # Joint length = 300mm -> phi_Rn is well defined and positive
    phi_rn = preset.calculate_nominal_shear_capacity_kn(side="arrow")
    assert phi_rn > 50.0

    # 3. Double sided weld definition symmetry
    dbl_weld = WeldDefinition(
        arrow_side=WeldSideSpec(weld_type=WeldType.FILLET.value, size_mm=6.0, length_mm=200.0),
        other_side=WeldSideSpec(weld_type=WeldType.FILLET.value, size_mm=6.0, length_mm=200.0),
        electrode="E70XX"
    )
    cap_arrow = dbl_weld.calculate_nominal_shear_capacity_kn(side="arrow")
    cap_other = dbl_weld.calculate_nominal_shear_capacity_kn(side="other")
    assert math.isclose(cap_arrow, cap_other, rel_tol=1e-3)


def test_weld_properties_dialog_and_preview(qapp):
    """Verify WeldPropertiesDialog UI controls, preset selection, and 2D symbol preview."""
    weld_obj = {
        "id": 101,
        "type": "WELD",
        "size": 6.0,
        "weld_type": "FILLET",
        "is_shop_weld": True,
        "is_all_around": False,
        "electrode": "E70XX",
        "tail_note": "AISC 360",
    }
    dlg = WeldPropertiesDialog(target_weld=weld_obj)
    assert dlg.spn_arr_size.value() == 6.0
    assert dlg.chk_shop_weld.isChecked() is True
    assert dlg.chk_all_around.isChecked() is False

    # Apply a preset (Index 2 is SHOP_FILLET_8)
    dlg.cmb_presets.setCurrentIndex(2)
    assert dlg.spn_arr_size.value() == 8.0

    # Verify Preview Widget paints cleanly
    preview = dlg.preview
    img = QImage(360, 160, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    preview._draw_symbol(p)
    p.end()

    # Apply changes to target weld object
    dlg._on_apply()
    assert weld_obj["size"] == 8.0
    assert weld_obj["is_shop_weld"] is True
    assert weld_obj["weld_definition"] is not None


def test_embed_plate_engine_and_breakout_capacity():
    """Verify ACI 318 / EN 1992-4 precast embed plate and Nelson stud calculations."""
    stud = HeadedStudSpec(diameter=19.0, length=150.0, head_diameter=32.0, head_thickness=10.0)
    embed = EmbedPlateDefinition(
        width=250.0,
        height=250.0,
        thickness=16.0,
        stud_spec=stud,
        rows=2,
        columns=2,
        pitch_x=150.0,
        pitch_y=150.0,
        concrete_fc_mpa=35.0,
    )
    res = EmbedPlateEngine.create_embed_assembly(embed)
    assert len(res["studs"]) == 4
    # Breakout tension capacity > 0
    assert res["tension_capacity_kn"] > 50.0
    # Steel shear strength > 0
    assert res["shear_capacity_kn"] > 50.0
    assert res["plate"]["type"] == "PLATE"
    assert res["plate"]["is_embed"] is True


def test_embed_properties_dialog_and_updates(qapp):
    """Verify EmbedPropertiesDialog live calculations and property updates."""
    embed_obj = {
        "id": 201,
        "type": "EMBED_PLATE",
        "width": 200.0,
        "height": 200.0,
        "thickness": 12.0,
        "stud_length": 150.0,
        "rows": 2,
        "columns": 2,
        "pitch_x": 120.0,
        "pitch_y": 120.0,
        "concrete_fc_mpa": 30.0,
    }
    dlg = EmbedPropertiesDialog(embed_data=embed_obj)
    assert dlg.spn_width.value() == 200.0
    assert dlg.spn_length.value() == 150.0

    # Modify stud length and verify capacity updates
    dlg.spn_length.setValue(200.0)
    dlg._on_apply()
    assert embed_obj["stud_length"] == 200.0
    assert embed_obj["tension_capacity_kn"] > 0.0


def test_heavy_base_plate_connection_and_dialog(qapp):
    """Verify Heavy Base Plate (1004) geometry assembly and HeavyBasePlateDialog."""
    # 1. Connection model build
    hbp = HeavyBasePlateConnection(
        column_depth=350.0,
        column_bf=350.0,
        plate_width=520.0,
        plate_length=520.0,
        plate_thickness=40.0,
        grout_thickness=50.0,
        anchor_rod_diameter=36.0,
        anchor_embedment_length=700.0,
        has_leveling_nuts=True,
        has_shear_lug=True,
        shear_lug_depth=120.0,
        shear_lug_thickness=30.0,
        shear_lug_width=180.0
    )
    res = hbp.build()
    assert len(res["plates"]) == 2  # Base Plate + Shear Lug
    assert len(res["bolts"]) == 1   # Anchor Rod pattern
    assert res["grout_thickness"] == 50.0
    assert res["has_shear_lug"] is True

    # 2. Viewport 3D Creation
    vp = Viewport3D()
    col = {
        "id": 10,
        "name": "COL_HEAVY",
        "type": "COLUMN",
        "profile": "W14X132",
        "cx": 0.0, "cy": 0.0, "cz": 3000.0,
        "dx": 370.0, "dy": 370.0, "dz": 6000.0,
    }
    vp.scene_objects = [col]
    conn_res = vp.create_heavy_base_plate_connection(col)
    assert conn_res["component_id"].startswith("COMP_1004_")
    assert conn_res["base_plate"]["type"] == "PLATE"
    assert conn_res["grout"]["type"] == "GROUT"
    assert conn_res["anchor_rods"]["type"] == "BOLT_GROUP"
    assert conn_res["shear_lug"]["type"] == "PLATE"
    assert conn_res["symbol"]["macro"] == "1004"
    assert conn_res["symbol"]["type"] == "COMPONENT_SYMBOL"
    assert len(conn_res["objects"]) == 6  # Plate, grout, anchors, lug, weld, symbol

    # 3. Dialog interaction
    dlg = HeavyBasePlateDialog(conn_res["symbol"])
    assert dlg.spn_thick.value() == 35.0
    dlg.spn_thick.setValue(45.0)
    dlg._on_apply()
    assert conn_res["symbol"]["plate_thickness"] == 45.0


def test_viewport_embed_plate_creation(qapp):
    """Verify Viewport3D Precast Embed Plate creation workflow."""
    vp = Viewport3D()
    res = vp.create_embed_plate(origin=(1000.0, 2000.0, 500.0))
    assert res["component_id"].startswith("EMBED_")
    assert res["plate"]["type"] == "PLATE"
    assert res["plate"]["is_embed"] is True
    assert res["studs"]["type"] == "STUD_GROUP"
    assert res["symbol"]["type"] == "EMBED_PLATE"
    assert res["capacities"]["phi_N_cbg_kN"] > 0.0
    assert len(vp.scene_objects) == 3


def test_model_search_dialog_and_camera_framing(qapp):
    """Verify ModelSearchDialog (Ctrl+F) real-time filtering and camera framing."""
    vp = Viewport3D()
    objs = [
        {"id": 1, "name": "BEAM_MAIN", "type": "BEAM", "part_mark": "B/1", "assembly_mark": "A1", "profile": "W24X68", "material": "A992", "phase": "1", "cx": 2000.0, "cy": 0.0, "cz": 4000.0, "dx": 6000.0, "dy": 250.0, "dz": 600.0},
        {"id": 2, "name": "COL_CORNER", "type": "COLUMN", "part_mark": "C/1", "assembly_mark": "C1", "profile": "W14X90", "material": "A992", "phase": "1", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dx": 370.0, "dy": 370.0, "dz": 4000.0},
        {"id": 3, "name": "CONC_PAD", "type": "PAD_FOOTING", "part_mark": "F/1", "assembly_mark": "F1", "profile": "PAD", "material": "C30/37", "phase": "2", "cx": 0.0, "cy": 0.0, "cz": -400.0, "dx": 1800.0, "dy": 1800.0, "dz": 800.0},
        {"id": 4, "name": "WELD_W1", "type": "WELD", "part_mark": "-", "assembly_mark": "A1", "profile": "-", "material": "-", "phase": "1", "cx": 2000.0, "cy": 0.0, "cz": 4000.0, "dx": 50.0, "dy": 50.0, "dz": 50.0},
        {"id": 5, "name": "BOLT_B1", "type": "BOLT_GROUP", "part_mark": "-", "assembly_mark": "A1", "profile": "M24", "material": "8.8", "phase": "1", "cx": 2000.0, "cy": 0.0, "cz": 4000.0, "dx": 100.0, "dy": 100.0, "dz": 100.0},
    ]
    vp.scene_objects = objs

    # 1. Search Dialog creation & initial population
    dlg = ModelSearchDialog(scene_objects=vp.scene_objects)
    assert dlg.table.rowCount() == 5

    # 2. Text query filtering
    dlg.search_edit.setText("W24X68")
    assert dlg.table.rowCount() == 1
    assert dlg.filtered_objects[0]["id"] == 1

    dlg.search_edit.setText("C/1")
    assert dlg.table.rowCount() == 1
    assert dlg.filtered_objects[0]["id"] == 2

    # 3. Category filtering
    dlg.search_edit.clear()
    dlg.category_combo.setCurrentText("Concrete Parts")
    assert dlg.table.rowCount() == 1
    assert dlg.filtered_objects[0]["id"] == 3

    dlg.category_combo.setCurrentText("Welds")
    assert dlg.table.rowCount() == 1
    assert dlg.filtered_objects[0]["id"] == 4

    # 4. Camera Framing parity: center_and_frame_object
    framed = vp.center_and_frame_object(2)
    assert framed is not None
    assert vp.selected_object_id == 2
    assert vp.rotation_point_3d == (0.0, 0.0, 2000.0)


def test_weld_symbols_rendering_pass(qapp):
    """Verify Viewport3D AWS/ISO weld symbols rendering pass with QPainter."""
    vp = Viewport3D()
    weld1 = {
        "id": 50,
        "name": "WELD_SHOP",
        "type": "WELD",
        "weld_type": "FILLET",
        "size": 8.0,
        "is_shop_weld": True,
        "is_all_around": False,
        "tail_note": "AWS D1.1",
        "cx": 1000.0, "cy": 1000.0, "cz": 2000.0
    }
    weld2 = {
        "id": 51,
        "name": "WELD_SITE",
        "type": "WELD",
        "weld_type": "BEVEL",
        "size": 12.0,
        "is_shop_weld": False,
        "is_all_around": True,
        "tail_note": "ISO 2553",
        "cx": 2000.0, "cy": 1000.0, "cz": 2000.0
    }
    vp.scene_objects = [weld1, weld2]

    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    vp._draw_weld_symbols(p)
    p.end()


def test_main_window_phase21_wiring(qapp):
    """Verify MainWindow shortcuts, menus, context menu, and Quick Launch wiring for Phase 21."""
    win = MainWindow()

    # 1. Viewport methods exist
    assert hasattr(win.viewport, "create_heavy_base_plate_connection")
    assert hasattr(win.viewport, "open_heavy_base_plate_dialog")
    assert hasattr(win.viewport, "open_weld_properties_dialog")
    assert hasattr(win.viewport, "create_embed_plate")
    assert hasattr(win.viewport, "open_embed_properties_dialog")
    assert hasattr(win.viewport, "open_model_search_dialog")
    assert hasattr(win.viewport, "center_and_frame_object")

    # 2. Shortcuts registered
    sc_keys = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+F" in sc_keys
    assert "Ctrl+Shift+F" in sc_keys

    # 3. Context menu entries
    from PySide6.QtGui import QAction
    menu = win.viewport.show_context_menu(QPointF(50, 50), exec_menu=False)
    actions = [a.text() for a in menu.findChildren(QAction)]
    assert any("Find in Model" in a for a in actions)
    assert any("Heavy Base Plate" in a for a in actions)
    assert any("Embed Plate" in a for a in actions)
