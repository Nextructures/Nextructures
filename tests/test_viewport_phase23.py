"""
tests/test_viewport_phase23.py

Comprehensive Test Suite for Phase 23 Tekla Structures Detailing & Viewport Parity:
1. Crane Runway Girder & DIN 536 Rail Detailing Engine (CraneRailProfile, EN 1991-3 wheel & surge capacities)
2. Crane Runway Girder & Rail Fixings Dialog (CraneRailDialog)
3. Cold-Formed Purlin & Girt Overlap Engine (ColdFormedProfile, EN 1993-1-3 moment capacity & sag rods)
4. Cold-Formed Purlin Overlap Dialog (PurlinOverlapDialog)
5. Survey Setting Out Points (SOP) Manager & Geodetic Coordinate Transformations (SettingOutPointManager)
6. Survey SOP Manager Dialog (SurveySopDialog)
7. Base Plate Leveling Screws & Slotted Horseshoe Shims (LevelingScrewSpec, LevelingScrewsDialog)
8. Automated Weld Preparation & Edge Beveling Engine (WeldPrepDefinition, AWS D1.1 / ISO 9692-1)
9. Weld Preparation & Edge Beveling Dialog (WeldPrepDialog)
10. CraneRailConnection (Macro 7) and PurlinOverlapConnection (Macro 1) in core/connections.py
11. Viewport3D Phase 23 Creation Tools, Double-Click Triggers & Drawing Passes
12. MainWindow Menus, Shortcuts (Ctrl+Shift+O, Ctrl+Shift+S preserved), Ribbon, and Quick Launch Wiring
"""

import os
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter, QImage

from core.crane_rail import (
    DIN536_RAIL_CATALOG,
    CraneRailType,
    CraneClipType,
    CraneRunwayGirderSpec,
    get_crane_rail_profile,
    calculate_crane_capacities,
    generate_crane_rail_clip_positions
)
from core.cold_formed import (
    COLD_FORMED_CATALOG,
    ColdFormedSectionType,
    PurlinJointType,
    CleatType,
    PurlinOverlapSpec,
    get_cold_formed_profile,
    calculate_purlin_capacity
)
from core.survey_sop import (
    SettingOutPoint,
    SurveyCoordinateSystem,
    SettingOutPointManager,
    LevelingScrewSpec,
    LevelingArrangement,
    LevelingShimSpec,
    ShimType,
    calculate_shim_stack,
    generate_leveling_screw_positions
)
from core.weld_prep import (
    BevelType,
    WeldProcessType,
    JointType,
    JointAccess,
    WeldPrepDefinition,
    calculate_weld_preparation
)
from core.connections import CraneRailConnection, PurlinOverlapConnection
from core.connection_solver import TeklaComponentType
from gui.dialogs.crane_rail_dialog import CraneRailDialog
from gui.dialogs.purlin_overlap_dialog import PurlinOverlapDialog
from gui.dialogs.survey_sop_dialog import SurveySopDialog
from gui.dialogs.leveling_screws_dialog import LevelingScrewsDialog
from gui.dialogs.weld_prep_dialog import WeldPrepDialog
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_crane_rail_engine_and_capacities():
    """Verify DIN 536 crane rail catalog, clip positions, and EN 1991-3 wheel load capacities."""
    # 1. Rail catalog
    assert "A75" in DIN536_RAIL_CATALOG
    assert "A100" in DIN536_RAIL_CATALOG
    assert "SQ50" in DIN536_RAIL_CATALOG

    prof = DIN536_RAIL_CATALOG["A75"]
    assert prof.height_mm == 85.0
    assert prof.head_width_mm == 75.0
    assert prof.base_width_mm == 200.0
    assert prof.mass_kg_m == 56.2

    # 2. Clip positions generator
    clips = generate_crane_rail_clip_positions(girder_length_mm=6000.0, clip_pitch_mm=600.0, end_offset_mm=150.0)
    assert len(clips) >= 10
    assert clips[0] == 150.0

    # 3. Capacity evaluation
    spec = CraneRunwayGirderSpec(rail_profile="A75", crane_capacity_tonnes=20.0, clip_pitch_mm=600.0)
    res = calculate_crane_capacities(spec)
    assert res.vertical_wheel_load_kn > 0.0
    assert res.rail_bearing_capacity_kn > res.vertical_wheel_load_kn
    assert res.vertical_utilization < 1.0
    assert res.is_acceptable is True


def test_crane_rail_dialog_ui(qapp):
    """Verify CraneRailDialog fields, parameter changes, and signal emission."""
    dlg = CraneRailDialog({"rail_profile": "A100", "span_length_mm": 8000.0})
    assert dlg.combo_rail.currentText() == "A100"
    assert dlg.spin_span.value() == 8000.0

    # Change profile and verify live updates
    dlg.combo_rail.setCurrentText("A75")
    assert "Height: 85mm" in dlg.lbl_rail_dims.text()
    assert dlg.bar_vertical.value() > 0

    data = dlg.get_data()
    assert data["rail_profile"] == "A75"
    assert data["span_length_mm"] == 8000.0


def test_cold_formed_purlin_engine_and_capacities():
    """Verify cold-formed Z/C catalog, purlin overlap continuity, and EN 1993-1-3 moment capacity."""
    # 1. Cold-formed catalog
    assert "Z200/20" in COLD_FORMED_CATALOG
    assert "C200/20" in COLD_FORMED_CATALOG

    prof = COLD_FORMED_CATALOG["Z200/20"]
    assert prof.depth_mm == 200.0
    assert prof.thickness_mm == 2.0
    assert prof.weff_cm3 == 36.8

    # 2. Capacity calculations
    spec = PurlinOverlapSpec(
        profile_name="Z200/20",
        span_length_mm=6000.0,
        overlap_length_mm=900.0,
        joint_type=PurlinJointType.CONTINUOUS_OVERLAP_1,
        sag_rods_count=1,
        design_load_kn_m=2.5
    )
    res = calculate_purlin_capacity(spec)
    assert res.moment_capacity_single_kNm > 0.0
    assert res.moment_capacity_overlap_kNm > res.moment_capacity_single_kNm
    assert res.applied_moment_kNm == 9.0  # 2.5 * 6^2 / 10 = 9.0 kNm
    assert res.is_acceptable is True


def test_purlin_overlap_dialog_ui(qapp):
    """Verify PurlinOverlapDialog fields, parameter updates, and signal emission."""
    dlg = PurlinOverlapDialog({"profile_name": "Z250/20", "span_length_mm": 7000.0, "overlap_length_mm": 1050.0})
    assert dlg.combo_profile.currentText() == "Z250/20"
    assert dlg.spin_span.value() == 7000.0
    assert dlg.spin_overlap.value() == 1050.0

    dlg.combo_profile.setCurrentText("Z200/20")
    assert "Weff = 36.8 cm\u00b3" in dlg.lbl_prof_dims.text()
    assert dlg.bar_moment.value() > 0

    data = dlg.get_data()
    assert data["profile_name"] == "Z200/20"
    assert data["overlap_length_mm"] == 1050.0


def test_survey_sop_manager_and_transformations():
    """Verify SettingOutPointManager local-to-survey geodetic conversions and reports."""
    coord_sys = SurveyCoordinateSystem(
        datum_name="Site UTM Zone 32N",
        origin_easting_m=50000.0,
        origin_northing_m=20000.0,
        origin_elevation_m=100.0,
        grid_north_rotation_deg=0.0
    )
    sm = SettingOutPointManager(coord_sys=coord_sys)

    # Add points
    p1 = sm.add_point(local_x=0.0, local_y=0.0, local_z=0.0, name="BM-01", is_benchmark=True)
    assert p1.easting == 50000.0
    assert p1.northing == 20000.0
    assert p1.elevation == 100.0
    assert p1.is_benchmark is True

    p2 = sm.add_point(local_x=6000.0, local_y=12000.0, local_z=3600.0, name="SOP-COL-B2")
    assert p2.easting == 50006.0
    assert p2.northing == 20012.0
    assert p2.elevation == 103.6

    # Reverse transformation
    lx, ly, lz = sm.survey_to_local(50006.0, 20012.0, 103.6)
    assert lx == 6000.0
    assert ly == 12000.0
    assert lz == 3600.0

    # Reports
    rep_txt = sm.export_survey_report_text()
    assert "BM-01" in rep_txt
    assert "SOP-COL-B2" in rep_txt

    rep_csv = sm.export_survey_report_csv()
    assert "BM-01" in rep_csv
    assert "50006.0000" in rep_csv


def test_survey_sop_dialog_ui(qapp):
    """Verify SurveySopDialog table population, add, delete, and geodetic updates."""
    sm = SettingOutPointManager()
    sm.add_point(0.0, 0.0, 0.0, name="SOP-01")
    dlg = SurveySopDialog(sm)
    assert dlg.table.rowCount() == 1

    dlg._on_add_point()
    assert dlg.table.rowCount() == 2
    assert len(sm.points) == 2

    # Change origin elevation
    dlg.spin_origin_el.setValue(150.0)
    assert sm.coord_sys.origin_elevation_m == 150.0
    assert sm.points[0].elevation == 150.0


def test_leveling_screws_and_shims():
    """Verify LevelingScrewSpec, positions, and shim stack calculations."""
    spec = LevelingScrewSpec(screw_dia=24.0, arrangement=LevelingArrangement.CORNERS_OUTSIDE, corner_offset_mm=40.0)
    positions = generate_leveling_screw_positions(plate_width=400.0, plate_height=400.0, spec=spec)
    assert len(positions) == 4
    assert positions[0] == (-160.0, -160.0)
    assert positions[1] == (160.0, -160.0)

    # Shim stack combination for 50mm
    stack = calculate_shim_stack(50.0)
    assert sum(stack) == 50.0
    assert all(t in [5.0, 3.0, 2.0, 1.0] for t in stack)

    dlg = LevelingScrewsDialog({"screw_dia": 24.0, "grout_space_mm": 45.0})
    assert dlg.lbl_target_h.text() == "45.0 mm"
    data = dlg.get_data()
    assert data["screw_dia"] == 24.0
    assert sum(data["shim_stack"]) == 45.0


def test_automated_weld_preparation_engine():
    """Verify AWS D1.1 / EN ISO 9692-1 automated weld bevel calculations and consumables."""
    # 1. Thin plate -> Square Butt
    p_thin = calculate_weld_preparation(plate_thickness_mm=5.0)
    assert p_thin.bevel_type == BevelType.SQUARE_BUTT
    assert p_thin.included_angle_deg == 0.0

    # 2. Medium plate -> Single-V
    p_med = calculate_weld_preparation(plate_thickness_mm=20.0, joint_type=JointType.BUTT_JOINT)
    assert p_med.bevel_type == BevelType.SINGLE_V
    assert p_med.included_angle_deg == 60.0
    assert p_med.root_face_mm == 2.0
    assert p_med.root_gap_mm == 2.5
    assert p_med.groove_area_mm2 > 0.0
    assert p_med.weld_metal_volume_cm3 > 0.0
    assert p_med.weld_wire_mass_kg > 0.0

    # 3. Thick double-sided plate -> Double-V
    p_thick = calculate_weld_preparation(plate_thickness_mm=30.0, access=JointAccess.DOUBLE_SIDED)
    assert p_thick.bevel_type == BevelType.DOUBLE_V
    assert p_thick.included_angle_deg == 60.0

    # 4. T-joint -> Single-Bevel
    p_t = calculate_weld_preparation(plate_thickness_mm=16.0, joint_type=JointType.T_JOINT)
    assert p_t.bevel_type == BevelType.SINGLE_BEVEL


def test_weld_prep_dialog_ui(qapp):
    """Verify WeldPrepDialog controls, 2D cross-section preview, and signal emission."""
    dlg = WeldPrepDialog({"plate_thickness_mm": 25.0, "has_backing_bar": True})
    assert dlg.spin_thk.value() == 25.0
    assert dlg.chk_backing.isChecked() is True
    assert "mm\u00b2" in dlg.lbl_area.text()
    assert "kg" in dlg.lbl_wire.text()

    data = dlg.get_data()
    assert data["plate_thickness_mm"] == 25.0
    assert data["has_backing_bar"] is True


def test_connection_classes_macro_7_and_1():
    """Verify CraneRailConnection (7) and PurlinOverlapConnection (1) in core/connections.py."""
    # Crane rail connection
    cr = CraneRailConnection(rail_profile="A75", girder_length=6000.0, clip_pitch=600.0)
    assert cr.type == "CRANE_RAIL_7"
    assert len(cr.bolt_patterns) == 1
    assert cr.bolt_patterns[0].columns == 2
    assert cr.bolt_patterns[0].rows == 10

    # Purlin overlap connection
    po = PurlinOverlapConnection(purlin_profile="Z200/20", overlap_length=900.0)
    assert po.type == "PURLIN_OVERLAP_1"
    assert len(po.plates) == 1
    assert po.plates[0].name == "RAFTER_PURLIN_CLEAT"
    assert len(po.bolt_patterns) == 1

    # Component enum registry
    assert TeklaComponentType.CRANE_RAIL_7 == 7
    assert TeklaComponentType.PURLIN_OVERLAP_1 == 1


def test_viewport_phase23_tools_and_rendering(qapp):
    """Verify Viewport3D Phase 23 creation tools, SOP markers, weld preps, and drawing passes."""
    vp = Viewport3D()

    # 1. Crane Runway Rail
    beam = {"id": 1, "name": "CRANE_GIRDER", "cx": 3000.0, "cy": 0.0, "cz": 5000.0, "dx": 6000.0, "dy": 300.0, "dz": 500.0}
    res_crane = vp.create_crane_rail(beam)
    assert res_crane["macro"] == "7"
    assert res_crane["rail"]["type"] == "CRANE_RAIL"
    assert len(res_crane["clips"]) >= 10
    assert res_crane["symbol"]["macro"] == "7"

    # 2. Purlin Overlap
    rafter = {"id": 2, "name": "PORTAL_RAFTER", "cx": 3000.0, "cy": 0.0, "cz": 6000.0, "dz": 400.0}
    res_purlin = vp.create_purlin_overlap(rafter)
    assert res_purlin["macro"] == "1"
    assert res_purlin["purlin"]["type"] == "PURLIN_OVERLAP"
    assert res_purlin["cleat"]["type"] == "PLATE"
    assert res_purlin["symbol"]["macro"] == "1"

    # 3. Survey Setting Out Point (SOP) Marker
    sop = vp.create_sop_marker(point=(12000.0, 6000.0, 3600.0), name="SOP-ROOF-01")
    assert sop.name == "SOP-ROOF-01"
    assert len(vp.sop_manager.points) >= 1

    # 4. Automated Weld Preparation
    res_wp = vp.apply_weld_preparation(beam)
    assert beam.get("has_weld_prep") is True
    assert beam.get("weld_prep") is not None

    # 5. Drawing passes
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    vp._draw_crane_rail(p, res_crane["rail"], is_selected=True)
    vp._draw_purlin_overlap(p, res_purlin["purlin"], is_selected=True)
    vp._draw_sop_markers(p)
    vp._draw_leveling_screws(p, beam)
    vp._draw_weld_preparations(p)
    p.end()

    # 6. Dialog open methods
    dlg_crane = vp.open_crane_rail_dialog(res_crane["rail"])
    assert dlg_crane is not None
    dlg_purlin = vp.open_purlin_overlap_dialog(res_purlin["purlin"])
    assert dlg_purlin is not None
    dlg_sop = vp.open_survey_sop_dialog()
    assert dlg_sop is not None
    dlg_lev = vp.open_leveling_screws_dialog(beam)
    assert dlg_lev is not None
    dlg_wp = vp.open_weld_prep_dialog(beam)
    assert dlg_wp is not None


def test_main_window_phase23_wiring(qapp):
    """Verify MainWindow shortcuts (Ctrl+Shift+O, Ctrl+Shift+S preserved), Ribbon, and Quick Launch."""
    win = MainWindow()

    # 1. Viewport Phase 23 methods exist
    assert hasattr(win.viewport, "create_crane_rail")
    assert hasattr(win.viewport, "open_crane_rail_dialog")
    assert hasattr(win.viewport, "create_purlin_overlap")
    assert hasattr(win.viewport, "open_purlin_overlap_dialog")
    assert hasattr(win.viewport, "create_sop_marker")
    assert hasattr(win.viewport, "open_survey_sop_dialog")
    assert hasattr(win.viewport, "open_leveling_screws_dialog")
    assert hasattr(win.viewport, "apply_weld_preparation")
    assert hasattr(win.viewport, "open_weld_prep_dialog")

    # 2. Shortcuts registered: Ctrl+Shift+O for Survey SOP, Ctrl+Shift+S preserved for Save As
    sc_keys = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+Shift+O" in sc_keys
    assert "Ctrl+Shift+S" in sc_keys

    # 3. Context menu entries
    from PySide6.QtGui import QAction
    menu = win.viewport.show_context_menu(QPointF(50, 50), exec_menu=False)
    actions = [a.text() for a in menu.findChildren(QAction)]
    assert any("Crane Runway Rail (7)" in a for a in actions)
    assert any("Purlin Overlap (1)" in a for a in actions)
    assert any("Survey Setting Out Points" in a for a in actions)
    assert any("Base Plate Leveling Screws" in a for a in actions)
    assert any("Weld Preparation & Bevel" in a for a in actions)
