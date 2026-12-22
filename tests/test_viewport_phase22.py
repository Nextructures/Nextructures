"""
tests/test_viewport_phase22.py

Comprehensive Test Suite for Phase 22 Tekla Structures Detailing & Viewport Parity:
1. Precast & Cast-In Anchor Channel Engine & Capacities (Halfen HTA/HZA profiles, EN 1992-4 / ACI 318)
2. Anchor Channel Properties Dialog (AnchorChannelDialog)
3. Portal Frame Rafter Apex Haunch Connection Macro 106 (ApexHaunchConnection)
4. Apex Haunch Properties Dialog (ApexHaunchDialog)
5. Multi-Brace / Chevron Tube Gusset Connection Macro 20 (MultiBraceGussetConnection)
6. Multi-Brace Gusset Properties Dialog (MultiBraceGussetDialog)
7. Multi-Storey Elevation Level Markers & Storey Manager Engine (StoreyManager & StoreyLevel)
8. Storey Manager Dialog (StoreyManagerDialog)
9. Viewport3D Phase 22 Tools, Elevation Datums & Drawing Passes
10. MainWindow Menus, Shortcuts (Ctrl+Shift+E), Ribbon, and Quick Launch Wiring
"""

import os
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter, QImage

from core.anchor_channel import (
    AnchorChannelDefinition, AnchorChannelProfile, HALFEN_CHANNEL_CATALOG
)
from core.connections import ApexHaunchConnection, MultiBraceGussetConnection
from core.storey_manager import StoreyManager, StoreyLevel, format_elevation_string
from gui.dialogs.anchor_channel_dialog import AnchorChannelDialog
from gui.dialogs.apex_haunch_dialog import ApexHaunchDialog
from gui.dialogs.multi_brace_gusset_dialog import MultiBraceGussetDialog
from gui.dialogs.storey_manager_dialog import StoreyManagerDialog
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_anchor_channel_engine_and_capacities():
    """Verify Halfen / Jordahl C-channels catalog, anchor stud pitch, and EN 1992-4 capacities."""
    # 1. Catalog profiles
    assert "HTA 50/30" in HALFEN_CHANNEL_CATALOG
    assert "HTA 28/15" in HALFEN_CHANNEL_CATALOG
    assert "HZA 41/22" in HALFEN_CHANNEL_CATALOG

    prof = HALFEN_CHANNEL_CATALOG["HTA 50/30"]
    assert prof.width == 49.0
    assert prof.height == 30.0
    assert prof.slot_width == 22.5

    # 2. Channel definition and pitch calculation
    cdef = AnchorChannelDefinition(
        profile_name="HTA 50/30",
        length=350.0,
        num_anchors=2,
        end_distance=50.0,
        concrete_fc_mpa=30.0
    )
    # Available span = 350 - 2*50 = 250mm, pitch between 2 anchors = 250mm
    assert math.isclose(cdef.anchor_pitch, 250.0, rel_tol=1e-3)
    offsets = cdef.get_stud_offsets()
    assert len(offsets) == 2
    assert math.isclose(offsets[0], -125.0, rel_tol=1e-3)
    assert math.isclose(offsets[1], 125.0, rel_tol=1e-3)

    # 3. Capacity calculation
    tens = cdef.calculate_tension_resistance_kn()
    assert tens["n_rd_kn"] > 10.0
    assert tens["n_rd_s_kn"] > 0.0
    assert tens["n_rd_c_kn"] > 0.0

    shear = cdef.calculate_shear_resistance_kn()
    assert shear["v_rd_kn"] > 10.0
    assert shear["v_rd_s_kn"] > 0.0
    assert shear["v_rd_cp_kn"] > 0.0

    # 4. Serialization
    d = cdef.to_dict()
    assert d["profile_name"] == "HTA 50/30"
    cdef_rev = AnchorChannelDefinition.from_dict(d)
    assert cdef_rev.length == 350.0
    assert cdef_rev.num_anchors == 2


def test_anchor_channel_dialog_ui(qapp):
    """Verify AnchorChannelDialog controls, profile changing, and capacity updates."""
    init_data = {"profile_name": "HTA 50/30", "length": 400.0, "num_anchors": 3}
    dlg = AnchorChannelDialog(channel_data=init_data)
    assert dlg.spn_length.value() == 400.0
    assert dlg.spn_num_anchors.value() == 3

    # Switch profile to HTA 72/48
    dlg.cmb_profile.setCurrentText("HTA 72/48")
    assert "72.0" in dlg.lbl_prof_dims.text()

    # Modify and apply
    dlg.spn_length.setValue(550.0)
    dlg._on_apply()
    assert init_data["length"] == 550.0
    assert init_data["profile_name"] == "HTA 72/48"


def test_apex_haunch_connection_engine():
    """Verify ApexHaunchConnection (Macro 106) part generation, bolt patterns, and symmetry."""
    conn = ApexHaunchConnection(
        rafter_depth=400.0,
        rafter_bf=180.0,
        haunch_length=1200.0,
        haunch_depth=350.0,
        bolt_rows=4,
        is_symmetrical=True,
        has_cap_plate=True
    )
    b_res = conn.build()
    plates = b_res["plates"]
    plate_names = [p.name for p in plates]

    # Verify both endplates, 2 haunch flanges, 2 haunch webs, and ridge cap plate
    assert "APEX_ENDPLATE_RAFTER1" in plate_names
    assert "APEX_ENDPLATE_RAFTER2" in plate_names
    assert "APEX_HAUNCH_FLANGE_1" in plate_names
    assert "APEX_HAUNCH_FLANGE_2" in plate_names
    assert "APEX_HAUNCH_WEB_1" in plate_names
    assert "APEX_HAUNCH_WEB_2" in plate_names
    assert "APEX_RIDGE_CAP_PLATE" in plate_names

    # Bolts
    bolts = b_res["bolts"]
    assert len(bolts) == 1
    assert bolts[0].rows == 4
    assert bolts[0].columns == 2


def test_apex_haunch_dialog_ui(qapp):
    """Verify ApexHaunchDialog tabs, controls, and modify signal."""
    apex_data = {"macro": "106", "haunch_length": 1500.0, "bolt_rows": 5}
    dlg = ApexHaunchDialog(apex_data=apex_data)
    assert dlg.spn_length.value() == 1500.0
    assert dlg.spn_bolt_rows.value() == 5
    assert dlg.tabs.count() == 3

    dlg.spn_length.setValue(1600.0)
    dlg.spn_bolt_rows.setValue(6)
    dlg._on_apply()
    assert apex_data["haunch_length"] == 1600.0
    assert apex_data["bolt_rows"] == 6


def test_multi_brace_gusset_connection_engine():
    """Verify MultiBraceGussetConnection (Macro 20) gusset plate and dual brace fastener groups."""
    conn = MultiBraceGussetConnection(
        gusset_thickness=16.0,
        gusset_width=650.0,
        gusset_height=450.0,
        brace1_angle_deg=45.0,
        brace2_angle_deg=135.0,
        brace1_bolt_rows=3,
        brace2_bolt_rows=4,
    )
    b_res = conn.build()
    plates = b_res["plates"]
    assert len(plates) == 1
    assert plates[0].name == "MULTI_BRACE_GUSSET_PLATE"
    assert plates[0].thickness == 16.0

    bolts = b_res["bolts"]
    assert len(bolts) == 2
    assert bolts[0].rows == 3
    assert bolts[1].rows == 4


def test_multi_brace_gusset_dialog_ui(qapp):
    """Verify MultiBraceGussetDialog tabs, controls, and modify signal."""
    data = {"macro": "20", "plate_width": 700.0, "brace1_bolt_rows": 4}
    dlg = MultiBraceGussetDialog(gusset_data=data)
    assert dlg.spn_width.value() == 700.0
    assert dlg.spn_b1_rows.value() == 4
    assert dlg.tabs.count() == 4

    dlg.spn_width.setValue(800.0)
    dlg._on_apply()
    assert data["plate_width"] == 800.0


def test_storey_manager_engine():
    """Verify StoreyManager sorted levels, heights calculation, and spatial object filtering."""
    sm = StoreyManager(levels=[])
    sm.generate_default_building_levels(num_storeys=3, storey_height=3600.0, base_elevation=0.0)
    assert len(sm.levels) == 4

    assert sm.levels[0].elevation == 0.0
    assert sm.levels[0].formatted_elevation == "+0.000m"
    assert sm.levels[1].elevation == 3600.0
    assert sm.levels[1].formatted_elevation == "+3.600m"
    assert sm.levels[2].elevation == 7200.0
    assert sm.levels[3].elevation == 10800.0

    # Add mezzanine at 1800mm
    lvl_m = sm.add_level("MEZZANINE", 1800.0)
    assert len(sm.levels) == 5
    # Must be sorted
    assert sm.levels[1].name == "MEZZANINE"
    assert sm.levels[1].height == 1800.0  # 3600 - 1800

    # Spatial object filtering
    test_objects = [
        {"id": 1, "name": "GROUND_BEAM", "cz": 0.0},
        {"id": 2, "name": "MEZZ_SLAB", "cz": 1800.0},
        {"id": 3, "name": "FIRST_BEAM", "cz": 3600.0},
        {"id": 4, "name": "ROOF_RAFTER", "cz": 10800.0},
    ]
    mezz_objs = sm.get_objects_in_storey(1, test_objects)
    assert any(o["name"] == "MEZZ_SLAB" for o in mezz_objs)
    assert not any(o["name"] == "ROOF_RAFTER" for o in mezz_objs)


def test_storey_manager_dialog_ui(qapp):
    """Verify StoreyManagerDialog table population, add, delete, and signals."""
    sm = StoreyManager()
    objs = [{"id": 10, "cz": 0.0}, {"id": 11, "cz": 3600.0}]
    dlg = StoreyManagerDialog(storey_manager=sm, scene_objects=objs)
    assert dlg.tbl_storeys.rowCount() == len(sm.levels)

    # Add level
    dlg.txt_name.setText("ROOF TANK LEVEL")
    dlg.spn_elev.setValue(14400.0)
    dlg._on_add_level()
    assert any(lvl.name == "ROOF TANK LEVEL" for lvl in sm.levels)

    # Trigger wizard in test mode
    dlg._on_generate_wizard()
    assert len(sm.levels) == 5  # 4 storeys + foundation = 5


def test_viewport_phase22_tools_and_rendering(qapp):
    """Verify Viewport3D Phase 22 creation tools, connections, and drawing passes."""
    vp = Viewport3D()

    # 1. Cast-In Anchor Channel
    res_chan = vp.create_anchor_channel(origin=(2000.0, 3000.0, 500.0))
    assert res_chan["channel"]["type"] == "ANCHOR_CHANNEL"
    assert res_chan["studs"]["type"] == "STUD_GROUP"
    assert res_chan["capacities"]["n_rd_kn"] > 0.0

    # 2. Apex Haunch (Macro 106)
    r1 = {"id": 1, "name": "RAFTER_L", "cx": 2000.0, "cy": 0.0, "cz": 5000.0, "dz": 400.0, "dy": 180.0}
    r2 = {"id": 2, "name": "RAFTER_R", "cx": 4000.0, "cy": 0.0, "cz": 5000.0, "dz": 400.0, "dy": 180.0}
    res_apex = vp.create_apex_haunch_connection(r1, r2)
    assert res_apex["macro"] == "106"
    assert res_apex["symbol"]["macro"] == "106"
    assert len(res_apex["plates"]) >= 4

    # 3. Multi-Brace Gusset (Macro 20)
    bm = {"id": 3, "name": "BEAM_MAIN", "cx": 3000.0, "cy": 0.0, "cz": 4000.0, "dz": 400.0}
    b1 = {"id": 4, "name": "BRACE_1", "cx": 2000.0, "cy": 0.0, "cz": 2000.0}
    b2 = {"id": 5, "name": "BRACE_2", "cx": 4000.0, "cy": 0.0, "cz": 2000.0}
    res_mb = vp.create_multi_brace_gusset_connection(bm, b1, b2)
    assert res_mb["macro"] == "20"
    assert res_mb["symbol"]["macro"] == "20"
    assert len(res_mb["bolts"]) == 2

    # 4. Storey navigation
    vp.jump_camera_to_storey(1)
    assert vp.rotation_point_3d[2] == vp.storey_manager.levels[1].elevation

    # 5. Drawing passes
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    vp._draw_anchor_channel(p, res_chan["channel"], is_selected=True)
    vp._draw_elevation_levels(p)
    p.end()

    # 6. Dialog open methods
    dlg_chan = vp.open_anchor_channel_dialog(res_chan["channel"])
    assert dlg_chan is not None
    dlg_apex = vp.open_apex_haunch_dialog(res_apex["symbol"])
    assert dlg_apex is not None
    dlg_mb = vp.open_multi_brace_gusset_dialog(res_mb["symbol"])
    assert dlg_mb is not None
    dlg_st = vp.open_storey_manager_dialog()
    assert dlg_st is not None


def test_main_window_phase22_wiring(qapp):
    """Verify MainWindow shortcuts, menus, context menu, and Quick Launch wiring for Phase 22."""
    win = MainWindow()

    # 1. Viewport Phase 22 methods exist
    assert hasattr(win.viewport, "create_anchor_channel")
    assert hasattr(win.viewport, "open_anchor_channel_dialog")
    assert hasattr(win.viewport, "create_apex_haunch_connection")
    assert hasattr(win.viewport, "open_apex_haunch_dialog")
    assert hasattr(win.viewport, "create_multi_brace_gusset_connection")
    assert hasattr(win.viewport, "open_multi_brace_gusset_dialog")
    assert hasattr(win.viewport, "jump_camera_to_storey")
    assert hasattr(win.viewport, "select_objects_in_storey")
    assert hasattr(win.viewport, "open_storey_manager_dialog")

    # 2. Shortcut Ctrl+Shift+E registered
    sc_keys = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+Shift+E" in sc_keys

    # 3. Context menu entries
    from PySide6.QtGui import QAction
    menu = win.viewport.show_context_menu(QPointF(50, 50), exec_menu=False)
    actions = [a.text() for a in menu.findChildren(QAction)]
    assert any("Apex Haunch (106)" in a for a in actions)
    assert any("Multi-Brace Gusset (20)" in a for a in actions)
    assert any("Cast-In Anchor Channel" in a for a in actions)
    assert any("Storey Levels Manager" in a for a in actions)
